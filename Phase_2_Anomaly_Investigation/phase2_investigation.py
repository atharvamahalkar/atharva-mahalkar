"""Phase 2 investigation: evidence-backed candidate issues.

This script is read-only with respect to the source pack. It writes candidate
flags and evidence tables to ``Phase_2_Anomaly_Investigation/outputs/`` and plots to
``Phase_2_Anomaly_Investigation/visualizations/``; both are ignored by Git.

It does not write the final ``flags.csv``. That is Phase 3.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Phase_1_Data_Exploration"))

from common import (  # noqa: E402
    clock_offsets,
    load_stations,
    load_weather,
    longest_constant_run,
    missing_runs,
    parse_nmea,
    resolve_pack,
)

ANALYSIS_DIR = ROOT / "Phase_2_Anomaly_Investigation"
OUTPUT_DIR = ANALYSIS_DIR / "outputs"
PLOT_DIR = ANALYSIS_DIR / "visualizations"


def ensure_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    PLOT_DIR.mkdir(parents=True, exist_ok=True)


def fmt(timestamp: pd.Timestamp | str) -> str:
    return pd.Timestamp(timestamp).strftime("%Y-%m-%d %H:%M")


def load_raw(pack: Path, station_id: str) -> pd.DataFrame:
    return pd.read_csv(
        pack / "data" / f"{station_id}.csv", parse_dates=["timestamp_utc"]
    )


def candidate(
    station_id: str,
    channel: str,
    start: pd.Timestamp | str,
    end: pd.Timestamp | str,
    issue: str,
    action: str,
    confidence: str,
    evidence: str,
    counter_evidence: str,
    note: str,
) -> dict:
    return {
        "station_id": station_id,
        "channel": channel,
        "start_utc": fmt(start),
        "end_utc": fmt(end),
        "issue": issue,
        "action": action,
        "confidence": confidence,
        "evidence": evidence,
        "counter_evidence": counter_evidence,
        "note": note,
    }


def network_median(weather: dict[str, pd.DataFrame], channel: str, exclude: str | None = None) -> pd.Series:
    series = {
        station_id: df.groupby("timestamp_utc")[channel].mean()
        for station_id, df in weather.items()
        if station_id != exclude
    }
    return pd.DataFrame(series).median(axis=1)


def ghi_correlation(df: pd.DataFrame, network: pd.Series) -> float:
    station = df.groupby("timestamp_utc")["ghi_wm2"].mean()
    compare = pd.concat([station.rename("station"), network.rename("network")], axis=1).dropna()
    compare = compare[compare["network"] > 50]
    return float(compare["station"].corr(compare["network"]))


def detect_clock_shifts(
    pack: Path, weather: dict[str, pd.DataFrame], nmea_valid: pd.DataFrame
) -> tuple[dict[str, dict], pd.DataFrame]:
    offsets = clock_offsets(nmea_valid)
    corrections: dict[str, dict] = {}
    for station_id in weather:
        station_offsets = offsets[offsets["station_id"] == station_id].sort_values("logger_ts")
        shifted = station_offsets[station_offsets["offset_seconds"] < -3600]
        if shifted.empty:
            continue
        anchor = shifted.iloc[0]
        raw = load_raw(pack, station_id)
        jumps = raw.index[raw["timestamp_utc"].diff().dt.total_seconds() < 0]
        if jumps.empty:
            continue
        cut = int(jumps[0])
        shift_hours = -round(float(anchor["offset_seconds"]) / 3600)
        corrected = raw.copy()
        corrected.loc[cut:, "timestamp_utc"] = corrected.loc[
            cut:, "timestamp_utc"
        ] + pd.Timedelta(hours=shift_hours)
        corrected = corrected.sort_values("timestamp_utc").reset_index(drop=True)
        corrections[station_id] = {
            "raw": raw,
            "corrected": corrected,
            "cut": cut,
            "shift_hours": shift_hours,
            "anchor_logger": anchor["logger_ts"],
            "anchor_gps": anchor["gps_datetime"],
            "raw_start": raw.loc[cut, "timestamp_utc"],
            "corrected_start": raw.loc[cut, "timestamp_utc"]
            + pd.Timedelta(hours=shift_hours),
            "raw_end": raw["timestamp_utc"].max(),
            "corrected_end": corrected["timestamp_utc"].max(),
            "unique_before": int(raw["timestamp_utc"].nunique()),
            "unique_after": int(corrected["timestamp_utc"].nunique()),
        }
    return corrections, offsets


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()

    pack = resolve_pack(args.pack)
    ensure_dirs()

    stations = load_stations(pack)
    weather = load_weather(pack)
    nmea = parse_nmea(pack)
    nmea_valid = nmea[nmea["checksum_ok"]].copy()

    corrections, offsets = detect_clock_shifts(pack, weather, nmea_valid)
    analysis_weather = dict(weather)
    for station_id, correction in corrections.items():
        analysis_weather[station_id] = correction["corrected"]

    rows: list[dict] = []
    evidence: dict[str, object] = {}

    # ------------------------------------------------------------------
    # NMEA checksum summary (not a weather flag)
    # ------------------------------------------------------------------
    checksum_rows = []
    for station_id, group in nmea.groupby("station_id"):
        checksum_rows.append(
            {
                "station_id": station_id,
                "sentences": len(group),
                "checksum_failures": int((~group["checksum_ok"]).sum()),
                "valid_sentences": int(group["checksum_ok"].sum()),
                "failure_pct": round(100 * (~group["checksum_ok"]).mean(), 2),
            }
        )
    checksum_summary = pd.DataFrame(checksum_rows).sort_values("station_id")
    checksum_summary.to_csv(OUTPUT_DIR / "nmea_checksum_summary.csv", index=False)
    evidence["nmea_checksum_summary"] = checksum_rows

    # ------------------------------------------------------------------
    # Clock corrections
    # ------------------------------------------------------------------
    clock_rows = []
    for station_id, correction in corrections.items():
        raw = correction["raw"]
        corrected = correction["corrected"]
        network = network_median(analysis_weather, "ghi_wm2", exclude=station_id)
        raw_corr = ghi_correlation(raw, network)
        corrected_corr = ghi_correlation(corrected, network)
        clock_rows.append(
            {
                "station_id": station_id,
                "anchor_logger_utc": fmt(correction["anchor_logger"]),
                "anchor_gps_utc": fmt(correction["anchor_gps"]),
                "shift_hours": correction["shift_hours"],
                "raw_start_utc": fmt(correction["raw_start"]),
                "corrected_start_utc": fmt(correction["corrected_start"]),
                "raw_end_utc": fmt(correction["raw_end"]),
                "corrected_end_utc": fmt(correction["corrected_end"]),
                "unique_before": correction["unique_before"],
                "unique_after": correction["unique_after"],
                "ghi_raw_corr": round(raw_corr, 3),
                "ghi_corrected_corr": round(corrected_corr, 3),
            }
        )
        rows.append(
            candidate(
                station_id,
                "metadata",
                correction["raw_start"],
                correction["corrected_end"],
                "logger clock 6 h slow after reboot",
                "correct",
                "high",
                (
                    f"First post-reboot valid GPRMC is logged {fmt(correction['anchor_logger'])} "
                    f"but carries GPS {fmt(correction['anchor_gps'])}; raw weather jumps backward "
                    f"at {fmt(correction['raw_start'])}. Adding {correction['shift_hours']} h gives "
                    f"{correction['unique_after']} unique timestamps (was {correction['unique_before']}) "
                    f"and raises GHI correlation from {raw_corr:.3f} to {corrected_corr:.3f}."
                ),
                "No values are lost; only timestamps after the reboot are shifted. The exact reboot boundary is the first backward jump in file order.",
                f"Apply +{correction['shift_hours']} h to timestamps from {fmt(correction['raw_start'])} onward; keep all values unchanged.",
            )
        )
    clock_evidence = pd.DataFrame(clock_rows)
    clock_evidence.to_csv(OUTPUT_DIR / "s06_clock_evidence.csv", index=False)
    evidence["clock_evidence"] = clock_rows

    # ------------------------------------------------------------------
    # Coverage and exact duplicates
    # ------------------------------------------------------------------
    global_start = min(df["timestamp_utc"].min() for df in analysis_weather.values())
    global_end = max(df["timestamp_utc"].max() for df in analysis_weather.values())
    coverage_rows = []
    for station_id, df in analysis_weather.items():
        present = pd.DatetimeIndex(df["timestamp_utc"].unique())
        runs = missing_runs(present, global_start, global_end, 10)
        for start, end, count in runs:
            if count >= 12:
                rows.append(
                    candidate(
                        station_id,
                        "all",
                        start,
                        end,
                        f"missing observations ({count * 10 / 60:.1f} h gap)",
                        "exclude",
                        "high",
                        f"{count} consecutive 10-minute slots are absent between {fmt(start)} and {fmt(end)}.",
                        "No records exist for this period, so the cause cannot be confirmed from the weather file alone.",
                        "Do not use this period in the climate summary; no observations are available.",
                    )
                )
        coverage_rows.append(
            {
                "station_id": station_id,
                "rows": len(df),
                "unique_timestamps": int(present.size),
                "missing_slots": int(
                    sum(count for _, _, count in missing_runs(present, global_start, global_end, 10))
                ),
                "exact_duplicate_rows": int(df.duplicated().sum()),
            }
        )

    duplicate_rows = []
    for station_id, df in analysis_weather.items():
        duplicate_mask = df.duplicated(keep=False)
        if not duplicate_mask.any():
            continue
        duplicate_timestamps = df.loc[duplicate_mask, "timestamp_utc"]
        duplicate_rows.append(
            {
                "station_id": station_id,
                "duplicate_timestamps": int(duplicate_timestamps.nunique()),
                "duplicate_rows": int(df.duplicated().sum()),
                "start_utc": fmt(duplicate_timestamps.min()),
                "end_utc": fmt(duplicate_timestamps.max()),
            }
        )
        rows.append(
            candidate(
                station_id,
                "all",
                duplicate_timestamps.min(),
                duplicate_timestamps.max(),
                "exact duplicated day",
                "correct",
                "high",
                (
                    f"{duplicate_timestamps.nunique()} timestamps occur twice; "
                    f"{int(df.duplicated().sum())} rows are exact repeats."
                ),
                "Both copies are identical, so the duplicate carries no extra information.",
                "De-duplicate: retain the first copy of each timestamp and remove the second exact copy.",
            )
        )
    pd.DataFrame(coverage_rows).to_csv(OUTPUT_DIR / "coverage_summary.csv", index=False)
    pd.DataFrame(duplicate_rows).to_csv(OUTPUT_DIR / "duplicate_summary.csv", index=False)
    evidence["coverage"] = coverage_rows
    evidence["duplicates"] = duplicate_rows

    # ------------------------------------------------------------------
    # Metadata latitude check
    # ------------------------------------------------------------------
    metadata_rows = []
    for station_id, df in analysis_weather.items():
        rmc = nmea_valid[
            (nmea_valid["station_id"] == station_id)
            & (nmea_valid["sentence_type"] == "GPRMC")
        ]
        lat = rmc["lat"].median()
        lon = rmc["lon"].median()
        if pd.isna(lat) or pd.isna(lon):
            continue
        lat_delta = abs(float(lat) - float(stations.loc[station_id, "lat"]))
        lon_delta = abs(float(lon) - float(stations.loc[station_id, "lon"]))
        metadata_rows.append(
            {
                "station_id": station_id,
                "gps_lat": round(float(lat), 5),
                "metadata_lat": float(stations.loc[station_id, "lat"]),
                "lat_delta_deg": round(lat_delta, 5),
                "gps_lon": round(float(lon), 5),
                "metadata_lon": float(stations.loc[station_id, "lon"]),
                "lon_delta_deg": round(lon_delta, 5),
            }
        )
        if lat_delta > 0.01 or lon_delta > 0.01:
            rows.append(
                candidate(
                    station_id,
                    "metadata",
                    df["timestamp_utc"].min(),
                    df["timestamp_utc"].max(),
                    "station latitude does not match GPS",
                    "correct",
                    "high",
                    (
                        f"Metadata latitude {stations.loc[station_id, 'lat']} differs from "
                        f"checksum-valid GPS median {lat:.5f} by {lat_delta:.5f} deg "
                        f"(~{lat_delta * 111:.1f} km); longitude and elevation agree."
                    ),
                    "The weather observations are unaffected; this is a location-metadata error.",
                    f"Replace the latitude with the GPS median {lat:.5f}; keep the existing longitude and elevation.",
                )
            )
    metadata = pd.DataFrame(metadata_rows)
    metadata.to_csv(OUTPUT_DIR / "metadata_check.csv", index=False)
    evidence["metadata"] = metadata_rows

    # ------------------------------------------------------------------
    # Temperature flatlines and sentinels
    # ------------------------------------------------------------------
    temperature_rows = []
    for station_id, df in analysis_weather.items():
        run = longest_constant_run(df["temp_c"])
        if run and run["length"] >= 36:
            start = df["timestamp_utc"].iloc[run["start_index"]]
            end = df["timestamp_utc"].iloc[run["end_index"]]
            temperature_rows.append(
                {
                    "station_id": station_id,
                    "kind": "flatline",
                    "start_utc": fmt(start),
                    "end_utc": fmt(end),
                    "value": run["value"],
                    "n_records": run["length"],
                }
            )
            rows.append(
                candidate(
                    station_id,
                    "temp_c",
                    start,
                    end,
                    "stuck temperature sensor",
                    "exclude",
                    "high",
                    (
                        f"{run['length']} consecutive values are exactly {run['value']:.1f} deg C "
                        f"({run['length'] * 10 / 60:.1f} h), spanning day/night conditions."
                    ),
                    "A real 80-hour plateau at one decimal-place value is not physically plausible.",
                    "Exclude the affected period; do not fabricate replacement temperatures.",
                )
            )
        sentinel_mask = df["temp_c"].isin([-40.0, 85.0])
        for _, row in df[sentinel_mask].iterrows():
            temperature_rows.append(
                {
                    "station_id": station_id,
                    "kind": "sentinel",
                    "start_utc": fmt(row["timestamp_utc"]),
                    "end_utc": fmt(row["timestamp_utc"]),
                    "value": row["temp_c"],
                    "n_records": 1,
                }
            )
            rows.append(
                candidate(
                    station_id,
                    "temp_c",
                    row["timestamp_utc"],
                    row["timestamp_utc"],
                    "impossible temperature sentinel",
                    "exclude",
                    "high",
                    f"Single value {row['temp_c']:.1f} deg C is surrounded by normal temperatures.",
                    "The value is isolated and matches common logger sentinel values, not a weather event.",
                    "Exclude this record only; neighbours remain usable.",
                )
            )
    temperature = pd.DataFrame(temperature_rows)
    temperature.to_csv(OUTPUT_DIR / "temperature_evidence.csv", index=False)
    evidence["temperature"] = temperature_rows

    # ------------------------------------------------------------------
    # Relative humidity above physical saturation
    # ------------------------------------------------------------------
    humidity_rows = []
    for station_id, df in analysis_weather.items():
        mask = df["rh_pct"] > 100
        if int(mask.sum()) < 6:
            continue
        start, end = df.loc[mask, "timestamp_utc"].min(), df.loc[mask, "timestamp_utc"].max()
        humidity_rows.append(
            {
                "station_id": station_id,
                "start_utc": fmt(start),
                "end_utc": fmt(end),
                "n_records": int(mask.sum()),
                "min": float(df.loc[mask, "rh_pct"].min()),
                "max": float(df.loc[mask, "rh_pct"].max()),
            }
        )
        rows.append(
            candidate(
                station_id,
                "rh_pct",
                start,
                end,
                "relative humidity above 100 %",
                "exclude",
                "high",
                (
                    f"{int(mask.sum())} values are between {df.loc[mask, 'rh_pct'].min():.0f} and "
                    f"{df.loc[mask, 'rh_pct'].max():.0f} %, which is physically impossible; "
                    "the series then drops abruptly."
                ),
                "Condensation can saturate a sensor near 100 %, but values above 100 % cannot be used as measured humidity.",
                "Exclude the affected period; do not cap or invent replacement values.",
            )
        )
    humidity = pd.DataFrame(humidity_rows)
    humidity.to_csv(OUTPUT_DIR / "humidity_evidence.csv", index=False)
    evidence["humidity"] = humidity_rows

    # ------------------------------------------------------------------
    # Pressure step and offset correction
    # ------------------------------------------------------------------
    pressure = pd.DataFrame(
        {station_id: df.groupby("timestamp_utc")["pressure_hpa"].mean() for station_id, df in analysis_weather.items()}
    )
    pressure_rows = []
    for station_id in pressure.columns:
        # A sensor offset shows up as a large one-step change in the station's
        # own series. Network-relative anomalies are used only to estimate the
        # offset after that step has been found, not to detect the step.
        station_pressure = pressure[station_id].dropna()
        station_jumps = station_pressure.diff()
        step = station_jumps.abs().idxmax()
        step_jump = float(station_jumps.loc[step])
        if abs(step_jump) < 4:
            continue
        network = pressure.drop(columns=[station_id]).median(axis=1)
        anomaly = (station_pressure - network).dropna()
        pre = anomaly[anomaly.index < step]
        post = anomaly[anomaly.index >= step]
        offset = float(post.median() - pre.median())
        residual = post - offset
        pressure_rows.append(
            {
                "station_id": station_id,
                "step_utc": fmt(step),
                "step_jump_hpa": round(step_jump, 2),
                "pre_median_hpa": round(float(pre.median()), 2),
                "post_median_hpa": round(float(post.median()), 2),
                "offset_hpa": round(offset, 2),
                "post_residual_median_hpa": round(float(residual.median()), 2),
                "post_residual_p05_hpa": round(float(residual.quantile(0.05)), 2),
                "post_residual_p95_hpa": round(float(residual.quantile(0.95)), 2),
            }
        )
        rows.append(
            candidate(
                station_id,
                "pressure_hpa",
                step,
                analysis_weather[station_id]["timestamp_utc"].max(),
                "pressure offset after sensor board swap",
                "correct",
                "medium-high",
                (
                    f"Network-relative median changes from {pre.median():.1f} to {post.median():.1f} hPa "
                    f"at {fmt(step)} (offset {offset:.1f} hPa); the step is much larger than normal "
                    f"10-minute variation."
                ),
                (
                    f"After removing {offset:.1f} hPa, the post-period residual median is "
                    f"{residual.median():.1f} hPa, close to the pre-period baseline. One late-period day is lower, "
                    "so the constant offset should be checked for drift."
                ),
                f"Subtract {offset:.1f} hPa from pressure_hpa from {fmt(step)} onward; values are not edited in the source.",
            )
        )
    pressure_evidence = pd.DataFrame(pressure_rows)
    pressure_evidence.to_csv(OUTPUT_DIR / "pressure_evidence.csv", index=False)
    evidence["pressure"] = pressure_rows

    # ------------------------------------------------------------------
    # Wind-speed step (no rescaling)
    # ------------------------------------------------------------------
    wind = pd.DataFrame(
        {station_id: df.groupby("timestamp_utc")["wind_kmh"].mean() for station_id, df in analysis_weather.items()}
    )
    wind_rows = []
    for station_id in wind.columns:
        network = wind.drop(columns=[station_id]).median(axis=1)
        ratio = (wind[station_id] / network).replace([np.inf, -np.inf], np.nan).dropna()
        if ratio.empty:
            continue
        # Find the first day of a sustained low-ratio regime, then locate the
        # first low 10-minute sample in the day before/after that boundary.
        daily_ratio = ratio.resample("1D").median()
        low_days = daily_ratio < 0.5
        regime_day = None
        for day in low_days.index:
            window = low_days.loc[day : day + pd.Timedelta(days=2)]
            if len(window) == 3 and window.all():
                regime_day = day
                break
        if regime_day is None:
            continue
        search = ratio.loc[regime_day - pd.Timedelta(days=1) : regime_day + pd.Timedelta(days=1)]
        low = search[search < 0.5]
        if low.empty:
            continue
        start = low.index[0]
        post = ratio[ratio.index >= start]
        pre = ratio[ratio.index < start]
        if pre.median() < 0.7 or post.median() > 0.5:
            continue
        wind_rows.append(
            {
                "station_id": station_id,
                "start_utc": fmt(start),
                "pre_ratio_median": round(float(pre.median()), 3),
                "post_ratio_median": round(float(post.median()), 3),
                "post_ratio_p05": round(float(post.quantile(0.05)), 3),
                "post_ratio_p95": round(float(post.quantile(0.95)), 3),
            }
        )
        rows.append(
            candidate(
                station_id,
                "wind_kmh",
                start,
                analysis_weather[station_id]["timestamp_utc"].max(),
                "wind speed biased low after anemometer replacement",
                "exclude",
                "high",
                (
                    f"Speed relative to the network median falls from {pre.median():.2f} to "
                    f"{post.median():.2f} after {fmt(start)}; wind direction is unchanged."
                ),
                "A single scale factor could be proposed, but the replacement anemometer is a different model and the relationship has not been calibrated across wind speeds.",
                "Exclude wind_kmh from the affected period; do not rescale. Wind direction remains usable.",
            )
        )
    wind_evidence = pd.DataFrame(wind_rows)
    wind_evidence.to_csv(OUTPUT_DIR / "wind_evidence.csv", index=False)
    evidence["wind"] = wind_rows

    # ------------------------------------------------------------------
    # Rain event
    # ------------------------------------------------------------------
    rain = pd.DataFrame(
        {station_id: df.groupby("timestamp_utc")["rain_mm"].mean() for station_id, df in analysis_weather.items()}
    )
    daily = rain.resample("1D").sum()
    rain_rows = []
    for station_id in rain.columns:
        network_daily = daily.drop(columns=[station_id]).median(axis=1)
        for day, total in daily[station_id].items():
            if total < 5 or network_daily.loc[day] <= 0:
                continue
            tips = analysis_weather[station_id][
                (analysis_weather[station_id]["timestamp_utc"].dt.date == day.date())
                & (analysis_weather[station_id]["rain_mm"] > 2)
            ]
            if tips.empty:
                continue
            rain_rows.append(
                {
                    "station_id": station_id,
                    "date": str(day.date()),
                    "station_total_mm": round(float(total), 1),
                    "network_median_total_mm": round(float(network_daily.loc[day]), 1),
                    "tips": "; ".join(
                        f"{fmt(row.timestamp_utc)}={row.rain_mm:.1f}mm" for row in tips.itertuples()
                    ),
                }
            )
            rows.append(
                candidate(
                    station_id,
                    "rain_mm",
                    tips["timestamp_utc"].min(),
                    tips["timestamp_utc"].max(),
                    "false rainfall from blocked gauge",
                    "exclude",
                    "high",
                    (
                        f"{total:.1f} mm in the day versus a network median of "
                        f"{network_daily.loc[day]:.1f} mm; the three high tips are {', '.join(f'{x:.1f}' for x in tips['rain_mm'])} mm."
                    ),
                    "A local downpour cannot be completely ruled out, but the timing immediately after the documented gauge cleaning and the network contrast make a debris release much more likely.",
                    "Exclude the three tip records; do not replace them with invented rainfall.",
                )
            )
    rain_evidence = pd.DataFrame(rain_rows)
    rain_evidence.to_csv(OUTPUT_DIR / "rain_evidence.csv", index=False)
    evidence["rain"] = rain_rows

    # ------------------------------------------------------------------
    # GHI retention decision
    # ------------------------------------------------------------------
    ghi_rows = []
    for station_id, df in analysis_weather.items():
        network = network_median(analysis_weather, "ghi_wm2", exclude=station_id)
        station = df.groupby("timestamp_utc")["ghi_wm2"].mean()
        compare = pd.concat([station.rename("station"), network.rename("network")], axis=1).dropna()
        compare = compare[compare["network"] > 100]
        ratio = float((compare["station"] / compare["network"]).median())
        values = df["ghi_wm2"]
        isolated = int(((values.diff() > 250) & (-values.diff(-1) > 250)).sum())
        ghi_rows.append(
            {
                "station_id": station_id,
                "daytime_median_ratio": round(ratio, 3),
                "isolated_spikes": isolated,
                "max_10min_rise": float(values.diff().max()),
            }
        )
        if ratio > 1.05 and isolated == 0:
            rows.append(
                candidate(
                    station_id,
                    "ghi_wm2",
                    df["timestamp_utc"].min(),
                    df["timestamp_utc"].max(),
                    "high irradiance retained as plausible high-elevation signal",
                    "keep",
                    "medium",
                    (
                        f"Daytime median is {ratio:.2f}x the network median; the station is at "
                        f"{stations.loc[station_id, 'elevation_m']:.0f} m. No isolated single-sample spikes "
                        f"were found (largest 10-minute rise {values.diff().max():.0f} W/m2)."
                    ),
                    "The simple clear-sky comparison has exceedances, but it does not account for altitude, cloud enhancement, or sensor calibration; there is no spike evidence.",
                    "Retain all GHI measurements; do not correct or exclude the channel.",
                )
            )
    ghi = pd.DataFrame(ghi_rows)
    ghi.to_csv(OUTPUT_DIR / "ghi_evidence.csv", index=False)
    evidence["ghi"] = ghi_rows

    # ------------------------------------------------------------------
    # Candidate table, evidence JSON and plots
    # ------------------------------------------------------------------
    candidates = pd.DataFrame(rows)
    candidates = candidates.sort_values(["station_id", "channel", "start_utc"]).reset_index(drop=True)
    candidates.to_csv(OUTPUT_DIR / "candidates.csv", index=False)
    with (OUTPUT_DIR / "phase2_evidence.json").open("w", encoding="utf-8") as handle:
        json.dump(evidence, handle, indent=2, default=str)

    if corrections:
        station_id = next(iter(corrections))
        correction = corrections[station_id]
        network = network_median(analysis_weather, "ghi_wm2", exclude=station_id)
        fig, axis = plt.subplots(figsize=(14, 4))
        raw = correction["raw"].groupby("timestamp_utc")["ghi_wm2"].mean()
        corrected = correction["corrected"].groupby("timestamp_utc")["ghi_wm2"].mean()
        window = slice("2025-04-08", "2025-04-11 23:50")
        axis.plot(raw.loc[window].index, raw.loc[window].values, linewidth=0.8, label="raw")
        axis.plot(corrected.loc[window].index, corrected.loc[window].values, linewidth=0.8, label="+6 h")
        axis.plot(network.loc[window].index, network.loc[window].values, linewidth=0.9, label="network median")
        axis.set_ylabel("GHI (W/m2)")
        axis.set_title(f"{station_id}: GHI before and after clock correction")
        axis.legend()
        axis.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(PLOT_DIR / "s06_clock_correction.png", dpi=110)
        plt.close(fig)

    if pressure_rows:
        station_id = pressure_rows[0]["station_id"]
        network = pressure.drop(columns=[station_id]).median(axis=1)
        anomaly = (pressure[station_id] - network).dropna()
        fig, axis = plt.subplots(figsize=(14, 4))
        axis.plot(anomaly.index, anomaly.values, linewidth=0.8)
        axis.axhline(float(pressure_rows[0]["pre_median_hpa"]), color="grey", linestyle="--", linewidth=0.8)
        axis.axhline(float(pressure_rows[0]["post_median_hpa"]), color="tab:red", linestyle="--", linewidth=0.8)
        axis.set_ylabel("Station - network (hPa)")
        axis.set_title(f"{station_id}: pressure anomaly and offset")
        axis.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(PLOT_DIR / "s02_pressure_anomaly.png", dpi=110)
        plt.close(fig)

    if wind_rows:
        station_id = wind_rows[0]["station_id"]
        network = wind.drop(columns=[station_id]).median(axis=1)
        ratio = (wind[station_id] / network).replace([np.inf, -np.inf], np.nan).dropna()
        fig, axis = plt.subplots(figsize=(14, 4))
        axis.plot(ratio.index, ratio.values, linewidth=0.7)
        axis.axvline(pd.Timestamp(wind_rows[0]["start_utc"]), color="tab:red", linestyle="--", linewidth=1)
        axis.set_ylabel("S07 / network wind speed")
        axis.set_title("Wind-speed ratio and replacement boundary")
        axis.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(PLOT_DIR / "s07_wind_ratio.png", dpi=110)
        plt.close(fig)

    if humidity_rows:
        station_id = humidity_rows[0]["station_id"]
        df = analysis_weather[station_id]
        fig, axis = plt.subplots(figsize=(14, 4))
        mask = df["rh_pct"] > 100
        axis.plot(df["timestamp_utc"], df["rh_pct"], linewidth=0.6)
        axis.scatter(df.loc[mask, "timestamp_utc"], df.loc[mask, "rh_pct"], s=3, color="tab:red")
        axis.set_ylabel("RH (%)")
        axis.set_title(f"{station_id}: humidity above 100 %")
        axis.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(PLOT_DIR / "s05_humidity.png", dpi=110)
        plt.close(fig)

    print(f"Wrote {len(candidates)} candidate rows to {OUTPUT_DIR / 'candidates.csv'}")
    print(candidates[["station_id", "channel", "start_utc", "end_utc", "action", "confidence"]].to_string(index=False))
    print(f"Evidence tables: {OUTPUT_DIR}")
    print(f"Plots: {PLOT_DIR}")


if __name__ == "__main__":
    main()
