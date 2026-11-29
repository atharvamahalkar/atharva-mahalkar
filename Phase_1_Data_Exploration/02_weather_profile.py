"""Phase 1 weather profiling: descriptive statistics, flatlines, steps, plots."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import (
    CHANNELS,
    OUTPUT_DIR,
    PLOT_DIR,
    ensure_output_dirs,
    load_stations,
    load_weather,
    longest_constant_run,
    resolve_pack,
)

CHANNEL_UNITS = {
    "temp_c": "deg C",
    "rh_pct": "%",
    "pressure_hpa": "hPa",
    "wind_kmh": "km/h",
    "wind_dir_deg": "degrees",
    "rain_mm": "mm / 10 min",
    "ghi_wm2": "W/m2",
}


def profile_weather(pack: Path) -> None:
    ensure_output_dirs()
    stations = load_stations(pack)
    weather = load_weather(pack)

    stats_rows = []
    flatline_rows = []
    step_rows = []

    for station_id, df in weather.items():
        for channel in CHANNELS:
            series = df[channel]
            run = longest_constant_run(series)
            stats_rows.append(
                {
                    "station_id": station_id,
                    "channel": channel,
                    "count": int(series.count()),
                    "missing": int(series.isna().sum()),
                    "min": series.min(),
                    "max": series.max(),
                    "mean": round(series.mean(), 3),
                    "median": series.median(),
                    "p01": series.quantile(0.01),
                    "p99": series.quantile(0.99),
                    "zeros": int((series == 0).sum()),
                    "negatives": int((series < 0).sum()),
                    "longest_constant_n": run["length"] if run else 0,
                    "longest_constant_value": run["value"] if run else None,
                    "longest_constant_start": df["timestamp_utc"].iloc[run["start_index"]]
                    if run
                    else pd.NaT,
                    "longest_constant_end": df["timestamp_utc"].iloc[run["end_index"]]
                    if run
                    else pd.NaT,
                }
            )
            if run and run["length"] >= 6:
                flatline_rows.append(
                    {
                        "station_id": station_id,
                        "channel": channel,
                        "constant_value": run["value"],
                        "n_records": run["length"],
                        "hours": round(run["length"] * 10 / 60, 2),
                        "start_utc": df["timestamp_utc"].iloc[run["start_index"]],
                        "end_utc": df["timestamp_utc"].iloc[run["end_index"]],
                    }
                )

            diffs = series.diff()
            median = diffs.median()
            mad = (diffs - median).abs().median()
            if mad and mad > 0:
                score = (diffs - median).abs() / (1.4826 * mad)
                candidates = score[(score > 8) & (diffs.abs() > 3 * mad)].nlargest(5)
                for index in candidates.index:
                    step_rows.append(
                        {
                            "station_id": station_id,
                            "channel": channel,
                            "timestamp_utc": df["timestamp_utc"].iloc[index],
                            "previous": series.iloc[index - 1],
                            "value": series.iloc[index],
                            "delta": round(diffs.iloc[index], 3),
                            "robust_score": round(float(score.iloc[index]), 1),
                        }
                    )

    stats = pd.DataFrame(stats_rows)
    flatlines = pd.DataFrame(flatline_rows)
    steps = pd.DataFrame(step_rows).sort_values(
        ["station_id", "channel", "robust_score"], ascending=[True, True, False]
    )
    stats.to_csv(OUTPUT_DIR / "weather_summary.csv", index=False)
    flatlines.to_csv(OUTPUT_DIR / "flatlines.csv", index=False)
    steps.to_csv(OUTPUT_DIR / "steps.csv", index=False)

    # ------------------------------------------------------------------
    # Per-station overview
    # ------------------------------------------------------------------
    for station_id, df in weather.items():
        name = stations.loc[station_id, "name"] if station_id in stations.index else ""
        fig, axes = plt.subplots(6, 1, figsize=(14, 12), sharex=True)
        panels = [
            ("temp_c", "Temperature", "#b2182b"),
            ("rh_pct", "Relative humidity", "#2166ac"),
            ("pressure_hpa", "Station pressure", "#4d4d4d"),
            ("wind_kmh", "Wind speed", "#1b7837"),
            ("rain_mm", "Rain per interval", "#762a83"),
            ("ghi_wm2", "GHI", "#e08214"),
        ]
        for axis, (channel, label, colour) in zip(axes, panels):
            if channel == "rain_mm":
                axis.vlines(
                    df["timestamp_utc"],
                    0,
                    df[channel],
                    color=colour,
                    linewidth=0.8,
                )
            else:
                axis.plot(
                    df["timestamp_utc"], df[channel], color=colour, linewidth=0.7
                )
            axis.set_ylabel(f"{label}\n({CHANNEL_UNITS[channel]})", fontsize=8)
            axis.grid(alpha=0.2)
        axes[0].set_title(f"{station_id} - {name}: 6-week overview (logger timestamps)")
        axes[-1].set_xlabel("UTC")
        fig.tight_layout()
        fig.savefig(PLOT_DIR / f"station_overview_{station_id}.png", dpi=110)
        plt.close(fig)

    # ------------------------------------------------------------------
    # Coverage heatmap (records per day)
    # ------------------------------------------------------------------
    daily_counts = {}
    for station_id, df in weather.items():
        daily_counts[station_id] = (
            df.set_index("timestamp_utc").resample("1D").size()
        )
    coverage = pd.DataFrame(daily_counts).fillna(0).T
    fig, axis = plt.subplots(figsize=(14, 4.5))
    image = axis.imshow(coverage.values, aspect="auto", cmap="YlGnBu", vmin=0, vmax=144)
    axis.set_yticks(range(len(coverage.index)))
    axis.set_yticklabels(coverage.index)
    axis.set_xticks(range(0, len(coverage.columns), 4))
    axis.set_xticklabels(
        [column.strftime("%d %b") for column in coverage.columns[::4]],
        rotation=45,
        ha="right",
    )
    axis.set_title("Records per day (expected 144)")
    fig.colorbar(image, ax=axis, label="records")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "coverage_heatmap.png", dpi=110)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()
    pack = resolve_pack(args.pack)
    profile_weather(pack)
    print(f"Wrote weather summaries and plots to {OUTPUT_DIR} / {PLOT_DIR}")
    print(pd.read_csv(OUTPUT_DIR / "coverage.csv").to_string(index=False))


if __name__ == "__main__":
    main()
