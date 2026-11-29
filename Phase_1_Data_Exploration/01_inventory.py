"""Phase 1 inventory: files, schemas, coverage, cadence and source hashes."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from common import (
    OUTPUT_DIR,
    ensure_output_dirs,
    expected_grid,
    infer_interval_min,
    load_stations,
    load_weather,
    markdown_table,
    missing_runs,
    parse_nmea,
    resolve_pack,
    sha256,
    station_files,
    write_json,
)


def build_inventory(pack: Path) -> dict:
    ensure_output_dirs()
    stations = load_stations(pack)
    weather = load_weather(pack)
    nmea = parse_nmea(pack)

    all_start = min(df["timestamp_utc"].min() for df in weather.values())
    all_end = max(df["timestamp_utc"].max() for df in weather.values())

    source_files = []
    for name in ["stations.csv", "maintenance_log.md"]:
        path = pack / name
        if path.exists():
            source_files.append(path)
    source_files.extend(station_files(pack, ".csv"))
    source_files.extend(station_files(pack, ".nmea"))
    pack_readme = pack / "data" / "README_pack.md"
    if pack_readme.exists():
        source_files.append(pack_readme)

    manifest = [
        {
            "path": str(path.relative_to(pack)).replace("\\", "/"),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
        for path in source_files
    ]

    coverage_rows = []
    weather_details = []
    for station_id, df in weather.items():
        interval = int(
            stations.loc[station_id, "logger_interval_min"]
            if station_id in stations.index
            and pd.notna(stations.loc[station_id, "logger_interval_min"])
            else infer_interval_min(df["timestamp_utc"])
        )
        expected = expected_grid(all_start, all_end, interval)
        present = pd.DatetimeIndex(df["timestamp_utc"].unique())
        missing = expected.difference(present)
        duplicate_timestamps = int(df["timestamp_utc"].duplicated().sum())
        gaps = df["timestamp_utc"].diff().dt.total_seconds().div(60).dropna()
        irregular = gaps[gaps != interval]

        runs = missing_runs(present, all_start, all_end, interval)
        coverage_rows.append(
            {
                "station_id": station_id,
                "rows": len(df),
                "unique_timestamps": int(present.size),
                "expected_records": len(expected),
                "missing_records": int(len(missing)),
                "duplicate_timestamp_rows": duplicate_timestamps,
                "first_utc": df["timestamp_utc"].min(),
                "last_utc": df["timestamp_utc"].max(),
                "interval_min": interval,
                "irregular_steps": int(len(irregular)),
                "largest_step_min": float(gaps.max()) if not gaps.empty else None,
                "longest_missing_run_hours": round(runs and max(r[2] for r in runs) * interval / 60, 2)
                if runs
                else 0.0,
            }
        )
        weather_details.append(
            {
                "station_id": station_id,
                "columns": list(df.columns),
                "null_counts": {c: int(df[c].isna().sum()) for c in df.columns if c != "station_id"},
                "dtypes": {c: str(df[c].dtype) for c in df.columns if c != "station_id"},
                "duplicate_rows_exact": int(df.duplicated().sum()),
                "missing_runs": [
                    {
                        "start_utc": start,
                        "end_utc": end,
                        "records": count,
                        "hours": round(count * interval / 60, 2),
                    }
                    for start, end, count in runs
                ],
            }
        )

    nmea_rows = []
    for station_id, group in nmea.groupby("station_id"):
        nmea_rows.append(
            {
                "station_id": station_id,
                "lines": int(len(group)),
                "rmc": int((group["sentence_type"] == "GPRMC").sum()),
                "gga": int((group["sentence_type"] == "GPGGA").sum()),
                "bad_checksum": int((~group["checksum_ok"]).sum()),
                "first_logger_utc": group["logger_ts"].min(),
                "last_logger_utc": group["logger_ts"].max(),
            }
        )

    inventory = {
        "pack": str(pack),
        "global_start_utc": all_start,
        "global_end_utc": all_end,
        "stations": stations.reset_index().to_dict(orient="records"),
        "coverage": coverage_rows,
        "weather_details": weather_details,
        "nmea": nmea_rows,
        "source_manifest": manifest,
    }

    write_json(OUTPUT_DIR / "inventory.json", inventory)
    pd.DataFrame(coverage_rows).to_csv(OUTPUT_DIR / "coverage.csv", index=False)
    pd.DataFrame(nmea_rows).to_csv(OUTPUT_DIR / "nmea_counts.csv", index=False)
    pd.DataFrame(manifest).to_csv(OUTPUT_DIR / "source_manifest.csv", index=False)

    coverage_md = markdown_table(
        coverage_rows,
        [
            "station_id",
            "rows",
            "unique_timestamps",
            "missing_records",
            "duplicate_timestamp_rows",
            "first_utc",
            "last_utc",
            "irregular_steps",
        ],
    )
    (OUTPUT_DIR / "data_inventory.md").write_text(
        "# Phase 1 data inventory\n\n"
        f"- Pack: `{pack}`\n"
        f"- Global window: **{all_start}** to **{all_end}** UTC\n"
        f"- Stations: **{len(weather)}**\n\n"
        "## Coverage\n\n"
        f"{coverage_md}\n",
        encoding="utf-8",
    )
    return inventory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()
    pack = resolve_pack(args.pack)
    inventory = build_inventory(pack)

    print(f"Pack: {pack}")
    print(f"Global window: {inventory['global_start_utc']} -> {inventory['global_end_utc']}")
    print("\nCoverage:")
    print(pd.DataFrame(inventory["coverage"]).to_string(index=False))
    print("\nNMEA:")
    print(pd.DataFrame(inventory["nmea"]).to_string(index=False))
    print(f"\nWrote {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
