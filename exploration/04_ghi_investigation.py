"""Phase 1 GHI investigation: solar context, spikes, network comparison.

This script is descriptive. It does not decide whether any GHI value is faulty.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import (
    OUTPUT_DIR,
    PLOT_DIR,
    clock_offsets,
    ensure_output_dirs,
    load_stations,
    load_weather,
    parse_nmea,
    resolve_pack,
    solar_elevation_deg,
)


def detect_clock_shift(
    station_id: str,
    df: pd.DataFrame,
    offsets: pd.DataFrame,
) -> tuple[pd.DataFrame, float, pd.Timestamp | None]:
    """Return a diagnostic copy with a detected NMEA clock shift applied."""
    duplicates = df.loc[df["timestamp_utc"].duplicated(keep=False), "timestamp_utc"]
    if duplicates.empty:
        return df.copy(), 0.0, None
    first_duplicate = duplicates.min()
    occurrences = df.index[df["timestamp_utc"] == first_duplicate].tolist()
    if len(occurrences) < 2:
        return df.copy(), 0.0, None
    cut = occurrences[1]
    station_offsets = offsets[
        (offsets["station_id"] == station_id)
        & (offsets["logger_ts"] >= first_duplicate)
    ]
    if station_offsets.empty:
        return df.copy(), 0.0, None
    # The offset is logger - GPS, so the correction has the opposite sign.
    shift_seconds = -round(station_offsets["offset_seconds"].median() / 3600) * 3600
    corrected = df.copy()
    corrected.loc[cut:, "timestamp_utc"] = corrected.loc[
        cut:, "timestamp_utc"
    ] + pd.Timedelta(seconds=shift_seconds)
    corrected = corrected.sort_values("timestamp_utc").reset_index(drop=True)
    return corrected, float(shift_seconds / 3600), first_duplicate


def investigate_ghi(pack: Path) -> None:
    ensure_output_dirs()
    stations = load_stations(pack)
    weather = load_weather(pack)
    offsets = clock_offsets(parse_nmea(pack))

    # Aggregate duplicate logger timestamps for the cross-station view only.
    # The per-station checks below still use the raw records.
    ghi = pd.DataFrame(
        {
            station_id: df.groupby("timestamp_utc")["ghi_wm2"].mean()
            for station_id, df in weather.items()
        }
    )
    network_median = ghi.median(axis=1)

    rows = []
    large_deltas = []
    for station_id, df in weather.items():
        lat = float(stations.loc[station_id, "lat"])
        lon = float(stations.loc[station_id, "lon"])
        elevation = np.array(
            [solar_elevation_deg(ts, lat, lon) for ts in df["timestamp_utc"]]
        )
        values = df["ghi_wm2"]
        night = (elevation < -2) & (values > 5)
        low_sun = (elevation > 0) & (elevation < 5) & (values > 50)
        clear_sky_limit = 1361.0 * np.cos(np.radians(90.0 - elevation))
        clear_sky_limit = np.clip(clear_sky_limit, 0, None)
        exceed = (elevation > 0) & (values > 1.05 * clear_sky_limit)

        up = values.diff()
        down = -values.diff(-1)
        isolated = (up > 250) & (down > 250)

        daytime = pd.DataFrame(
            {"ghi": values.values, "median": network_median.reindex(df["timestamp_utc"]).values}
        ).dropna()
        daytime = daytime[daytime["median"] > 100]
        ratio = (daytime["ghi"] / daytime["median"]).median() if not daytime.empty else np.nan

        rows.append(
            {
                "station_id": station_id,
                "max_ghi": values.max(),
                "night_ghi_gt5": int(night.sum()),
                "night_ghi_max": values[night].max() if night.any() else 0,
                "low_sun_ghi_gt50": int(low_sun.sum()),
                "clear_sky_exceedances": int(exceed.sum()),
                "max_10min_rise": up.max(),
                "max_10min_fall": down.max(),
                "isolated_spikes": int(isolated.sum()),
                "daytime_median_ratio": round(float(ratio), 3),
            }
        )

        for index in up.nlargest(8).index:
            large_deltas.append(
                {
                    "station_id": station_id,
                    "timestamp_utc": df["timestamp_utc"].iloc[index],
                    "previous": values.iloc[index - 1],
                    "value": values.iloc[index],
                    "delta": up.iloc[index],
                    "solar_elevation_deg": round(float(elevation[index]), 2),
                }
            )

    summary = pd.DataFrame(rows).sort_values("station_id")
    summary.to_csv(OUTPUT_DIR / "ghi_summary.csv", index=False)
    pd.DataFrame(large_deltas).sort_values("delta", ascending=False).to_csv(
        OUTPUT_DIR / "ghi_large_deltas.csv", index=False
    )

    # GHI overview: all stations plus network median
    fig, axis = plt.subplots(figsize=(14, 4.5))
    for station_id in ghi.columns:
        axis.plot(ghi.index, ghi[station_id], linewidth=0.5, alpha=0.55, label=station_id)
    axis.plot(ghi.index, network_median, color="black", linewidth=1.1, label="network median")
    axis.set_ylabel("GHI (W/m2)")
    axis.set_xlabel("UTC")
    axis.set_title("GHI at all stations (logger timestamps)")
    axis.grid(alpha=0.2)
    axis.legend(ncol=9, fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "ghi_all_stations.png", dpi=110)
    plt.close(fig)

    # Distribution of 10-minute changes
    fig, axis = plt.subplots(figsize=(9, 4))
    for station_id, df in weather.items():
        axis.hist(df["ghi_wm2"].diff().dropna(), bins=80, alpha=0.35, label=station_id)
    axis.set_xlabel("10-minute GHI change (W/m2)")
    axis.set_ylabel("count")
    axis.set_title("Distribution of 10-minute GHI changes")
    axis.legend(ncol=4, fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "ghi_delta_distribution.png", dpi=110)
    plt.close(fig)

    # Diagnostic: any station with duplicated timestamps gets a clock-shift view
    diagnostics = []
    for station_id, df in weather.items():
        corrected, shift_hours, anchor = detect_clock_shift(station_id, df, offsets)
        if shift_hours == 0:
            continue
        raw_series = df.groupby("timestamp_utc")["ghi_wm2"].mean()
        corrected_series = corrected.groupby("timestamp_utc")["ghi_wm2"].mean()
        compare = pd.DataFrame(
            {
                "raw": raw_series.reindex(network_median.index),
                "corrected": corrected_series.reindex(network_median.index),
                "network": network_median,
            }
        ).dropna()
        compare = compare[compare["network"] > 50]
        diagnostics.append(
            {
                "station_id": station_id,
                "shift_hours": shift_hours,
                "anchor_duplicate_timestamp": anchor,
                "raw_correlation": round(float(compare["raw"].corr(compare["network"])), 3),
                "corrected_correlation": round(
                    float(compare["corrected"].corr(compare["network"])), 3
                ),
                "raw_mean_abs_deviation": round(
                    float((compare["raw"] - compare["network"]).abs().mean()), 1
                ),
                "corrected_mean_abs_deviation": round(
                    float((compare["corrected"] - compare["network"]).abs().mean()), 1
                ),
            }
        )

        window = compare.loc[
            compare.index >= pd.Timestamp("2025-04-08")
        ].head(600)
        fig, axis = plt.subplots(figsize=(14, 4))
        axis.plot(window.index, window["raw"], linewidth=0.8, label="raw")
        axis.plot(window.index, window["corrected"], linewidth=0.8, label="+6 h diagnostic")
        axis.plot(window.index, window["network"], linewidth=0.9, label="network median")
        axis.set_ylabel("GHI (W/m2)")
        axis.set_title(f"{station_id}: GHI before and after detected clock shift")
        axis.legend(fontsize=8)
        axis.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(PLOT_DIR / f"{station_id}_ghi_clock_diagnostic.png", dpi=110)
        plt.close(fig)

    pd.DataFrame(diagnostics).to_csv(OUTPUT_DIR / "ghi_clock_diagnostics.csv", index=False)
    summary.to_csv(OUTPUT_DIR / "ghi_summary.csv", index=False)

    print(summary.to_string(index=False))
    if diagnostics:
        print("\nClock-shift diagnostic:")
        print(pd.DataFrame(diagnostics).to_string(index=False))
    print(f"\nWrote GHI summaries and plots to {OUTPUT_DIR} / {PLOT_DIR}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()
    pack = resolve_pack(args.pack)
    investigate_ghi(pack)


if __name__ == "__main__":
    main()
