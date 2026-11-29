"""Phase 1 GPS/NMEA profiling: sentence mix, fix quality, coordinates and clock."""

from __future__ import annotations

import argparse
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
    markdown_table,
    parse_nmea,
    resolve_pack,
)


def profile_gps(pack: Path) -> None:
    ensure_output_dirs()
    stations = load_stations(pack)
    nmea = parse_nmea(pack)
    offsets = clock_offsets(nmea)

    summary_rows = []
    gap_rows = []
    for station_id, group in nmea.groupby("station_id"):
        rmc = group[group["sentence_type"] == "GPRMC"]
        gga = group[group["sentence_type"] == "GPGGA"]
        station_offsets = offsets[offsets["station_id"] == station_id]
        lat = rmc["lat"].median()
        lon = rmc["lon"].median()
        alt = gga["alt_m"].median()

        station_gaps = rmc["logger_ts"].sort_values().diff().dt.total_seconds().div(3600)
        for index in np.where(station_gaps > 1.5)[0]:
            gap_rows.append(
                {
                    "station_id": station_id,
                    "start_utc": rmc["logger_ts"].sort_values().iloc[index - 1],
                    "end_utc": rmc["logger_ts"].sort_values().iloc[index],
                    "gap_hours": round(float(station_gaps.iloc[index]), 2),
                }
            )

        summary_rows.append(
            {
                "station_id": station_id,
                "rmc": len(rmc),
                "gga": len(gga),
                "bad_checksum": int((~group["checksum_ok"]).sum()),
                "void_rmc": int((rmc["status"] == "V").sum()),
                "gga_fix_counts": dict(gga["fix"].value_counts()),
                "hdop_max": gga["hdop"].max(),
                "nsat_min": gga["nsat"].min(),
                "lat_median": round(float(lat), 5) if pd.notna(lat) else None,
                "lon_median": round(float(lon), 5) if pd.notna(lon) else None,
                "lat_metadata": float(stations.loc[station_id, "lat"]),
                "lon_metadata": float(stations.loc[station_id, "lon"]),
                "lat_delta_deg": round(abs(float(lat) - stations.loc[station_id, "lat"]), 5)
                if pd.notna(lat)
                else None,
                "lon_delta_deg": round(abs(float(lon) - stations.loc[station_id, "lon"]), 5)
                if pd.notna(lon)
                else None,
                "alt_median_m": round(float(alt), 1) if pd.notna(alt) else None,
                "alt_metadata_m": float(stations.loc[station_id, "elevation_m"]),
                "offset_median_s": round(float(station_offsets["offset_seconds"].median()), 1)
                if not station_offsets.empty
                else None,
                "offset_min_s": round(float(station_offsets["offset_seconds"].min()), 1)
                if not station_offsets.empty
                else None,
                "offset_max_s": round(float(station_offsets["offset_seconds"].max()), 1)
                if not station_offsets.empty
                else None,
            }
        )

    summary = pd.DataFrame(summary_rows).sort_values("station_id")
    summary.to_csv(OUTPUT_DIR / "gps_summary.csv", index=False)
    pd.DataFrame(gap_rows).to_csv(OUTPUT_DIR / "gps_gaps.csv", index=False)

    offsets["date"] = offsets["logger_ts"].dt.date
    daily = (
        offsets.groupby(["station_id", "date"])["offset_seconds"]
        .median()
        .reset_index()
    )
    daily.to_csv(OUTPUT_DIR / "gps_clock_offsets.csv", index=False)

    # Clock-offset plot
    fig, axis = plt.subplots(figsize=(14, 4.5))
    for station_id, group in offsets.groupby("station_id"):
        axis.plot(
            group["logger_ts"],
            group["offset_seconds"] / 3600.0,
            linewidth=0.9,
            label=station_id,
        )
    axis.axhline(0, color="black", linewidth=0.7)
    axis.set_ylabel("logger - GPS (hours)")
    axis.set_xlabel("UTC")
    axis.set_title("Logger clock offset from GPS")
    axis.grid(alpha=0.25)
    axis.legend(ncol=8, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "gps_clock_offsets.png", dpi=110)
    plt.close(fig)

    # Coordinate comparison table (markdown, no raw series)
    coord_md = markdown_table(
        summary_rows,
        [
            "station_id",
            "lat_median",
            "lat_metadata",
            "lat_delta_deg",
            "lon_median",
            "lon_metadata",
            "lon_delta_deg",
            "alt_median_m",
            "alt_metadata_m",
        ],
    )
    (OUTPUT_DIR / "gps_notes.md").write_text(
        "# Phase 1 GPS/NMEA notes\n\n"
        "## Sentence mix and fix quality\n\n"
        f"{markdown_table(summary_rows, ['station_id','rmc','gga','bad_checksum','void_rmc','hdop_max','nsat_min','offset_median_s','offset_min_s','offset_max_s'])}\n\n"
        "## Coordinate comparison\n\n"
        f"{coord_md}\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()
    pack = resolve_pack(args.pack)
    profile_gps(pack)
    print(pd.read_csv(OUTPUT_DIR / "gps_summary.csv").to_string(index=False))
    print(f"\nWrote GPS summaries and plots to {OUTPUT_DIR} / {PLOT_DIR}")


if __name__ == "__main__":
    main()
