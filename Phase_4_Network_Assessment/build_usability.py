"""Build the Phase 4 station/channel usability table from flags.csv.

The original data pack is read-only.  This script reads the pack and the
validated Phase 3 flags, applies the flags as reporting rules, and writes a
coverage table.  It does not edit source data and it does not apply corrections
to the source files.

Usage:
    python Phase_4_Network_Assessment/build_usability.py --pack . --flags flags.csv
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

CHANNELS = [
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2",
]
OUTPUT_COLUMNS = [
    "station_id",
    "channel",
    "total_expected_records",
    "usable_records",
    "excluded_records",
    "corrected_records",
    "coverage_pct",
    "status",
    "evidence",
    "limitations",
]


def _parse_hours(note: str) -> int | None:
    match = re.search(r"apply\s+\+?(\d+)\s*h", note, re.IGNORECASE)
    return int(match.group(1)) if match else None


def _parse_offset(note: str) -> float | None:
    match = re.search(r"subtract\s+([\d.]+)\s*hpa", note, re.IGNORECASE)
    return float(match.group(1)) if match else None


def _parse_gps_latitude(note: str) -> float | None:
    match = re.search(r"gps median\s+([\d.]+)", note, re.IGNORECASE)
    return float(match.group(1)) if match else None


def load_flags(path: Path) -> pd.DataFrame:
    flags = pd.read_csv(path)
    required = {"station_id", "channel", "start_utc", "end_utc", "issue", "action", "note"}
    missing = required.difference(flags.columns)
    if missing:
        raise ValueError(f"flags file is missing columns: {sorted(missing)}")
    flags["start_utc"] = pd.to_datetime(flags["start_utc"])
    flags["end_utc"] = pd.to_datetime(flags["end_utc"])
    return flags


def load_pack(pack_path: Path):
    stations = pd.read_csv(pack_path / "stations.csv")
    frames: dict[str, pd.DataFrame] = {}
    for station_id in stations["station_id"]:
        frame = pd.read_csv(pack_path / "data" / f"{station_id}.csv")
        frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"])
        # Keep file order: the clock-correction boundary is the first backward
        # jump in the raw logger order, not in sorted timestamp order.
        frames[station_id] = frame.reset_index(drop=True)
    return stations, frames


def expected_grid(frames: dict[str, pd.DataFrame], stations: pd.DataFrame) -> pd.DatetimeIndex:
    start = min(frame["timestamp_utc"].min() for frame in frames.values())
    end = max(frame["timestamp_utc"].max() for frame in frames.values())
    interval = int(stations["logger_interval_min"].mode().iloc[0])
    return pd.date_range(start, end, freq=f"{interval}min")


def clock_shift(frame: pd.DataFrame, flags: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Return corrected timestamps and a mask of rows whose timestamp changed.

    The cut point is the first backward jump in raw file order, matching the
    Phase 3 checker.  Using the flag start time alone would also shift the
    correct pre-reboot rows that share the same clock times.
    """
    timestamps = frame["timestamp_utc"].copy()
    shifted = pd.Series(False, index=frame.index)
    clock_flags = flags[
        (flags["channel"] == "metadata")
        & (flags["action"] == "correct")
        & flags["issue"].str.contains("clock", case=False, na=False)
    ]
    for flag in clock_flags.itertuples(index=False):
        hours = _parse_hours(flag.note)
        if hours is None:
            raise ValueError(f"Could not parse clock correction hours from: {flag.note}")
        diffs = frame["timestamp_utc"].diff().dt.total_seconds()
        backward = diffs[diffs < 0]
        if backward.empty:
            raise ValueError("Clock flag is present but no backward jump was found in raw order")
        cut_pos = int(backward.index[0])
        timestamps.loc[cut_pos:] = timestamps.loc[cut_pos:] + pd.Timedelta(hours=hours)
        shifted.loc[cut_pos:] = True
        break
    return timestamps, shifted


def compute_counts(
    frame: pd.DataFrame,
    channel: str,
    station_flags: pd.DataFrame,
    expected: pd.DatetimeIndex,
    shifted_mask: pd.Series,
    duplicate_rows: int,
) -> tuple[int, int, int, int]:
    """Return usable, excluded, corrected, and expected records for one channel."""
    total_expected = len(expected)

    # Duplicate rows are removed for coverage.  They are not extra observations.
    valid_timestamps = frame.loc[frame[channel].notna(), "timestamp_utc"]
    unique_usable = valid_timestamps.nunique()

    excluded_row_mask = pd.Series(False, index=frame.index)
    missing_slots = 0
    for flag in station_flags.itertuples(index=False):
        if flag.action != "exclude":
            continue
        if flag.channel not in (channel, "all"):
            continue
        if "missing observations" in flag.issue.lower():
            missing_slots += int(((expected >= flag.start_utc) & (expected <= flag.end_utc)).sum())
        else:
            excluded_row_mask |= (frame["timestamp_utc"] >= flag.start_utc) & (
                frame["timestamp_utc"] <= flag.end_utc
            )
    excluded = int(excluded_row_mask.sum()) + missing_slots
    usable = int(unique_usable - excluded_row_mask.sum())

    corrected_row_mask = pd.Series(False, index=frame.index)
    corrected_duplicates = 0
    for flag in station_flags.itertuples(index=False):
        if flag.action != "correct":
            continue
        if flag.channel == "metadata" and "clock" in flag.issue.lower():
            corrected_row_mask |= shifted_mask
        elif flag.channel == "all" and "duplicate" in flag.issue.lower():
            corrected_duplicates += duplicate_rows
        elif flag.channel == channel:
            corrected_row_mask |= (frame["timestamp_utc"] >= flag.start_utc) & (
                frame["timestamp_utc"] <= flag.end_utc
            )
    corrected = int(corrected_row_mask.sum()) + corrected_duplicates

    if usable + excluded != total_expected:
        raise ValueError(
            f"{channel}: usable {usable} + excluded {excluded} != expected {total_expected}"
        )
    if corrected > total_expected:
        raise ValueError(f"{channel}: corrected records exceed expected records")
    return usable, excluded, corrected, total_expected


def channel_evidence(
    station_id: str,
    channel: str,
    frame: pd.DataFrame,
    station_flags: pd.DataFrame,
    usable: int,
    excluded: int,
    corrected: int,
    total_expected: int,
) -> tuple[str, str]:
    applicable = station_flags[
        station_flags["channel"].isin([channel, "all"])
        | (
            (station_flags["channel"] == "metadata")
            & station_flags["issue"].str.contains("clock", case=False, na=False)
        )
    ]
    if applicable.empty:
        return (
            f"No validated issue; {usable:,} of {total_expected:,} expected records are usable.",
            "Heuristic checks only; this is not a calibration certificate.",
        )

    evidence: list[str] = []
    limitations: list[str] = []
    exclude_counts: dict[str, int] = {}
    rh_above = 0

    for flag in applicable.itertuples(index=False):
        issue = flag.issue
        action = flag.action
        if action == "keep":
            evidence.append(f"Retained after review: {issue}.")
            limitations.append("Retention is not an independent calibration certificate.")
        elif action == "exclude":
            if "missing observations" in issue.lower():
                exclude_counts[issue] = exclude_counts.get(issue, 0) + excluded
                limitations.append("The gap cause is not proven by the weather file alone.")
            else:
                interval = (frame["timestamp_utc"] >= flag.start_utc) & (
                    frame["timestamp_utc"] <= flag.end_utc
                )
                count = int(interval.sum())
                exclude_counts[issue] = exclude_counts.get(issue, 0) + count
                if channel == "rh_pct" and "humidity" in issue.lower():
                    rh_above += int((frame.loc[interval, "rh_pct"] > 100).sum())
        elif action == "correct":
            if channel == "metadata" or flag.channel == "metadata":
                if "clock" in issue.lower():
                    hours = _parse_hours(flag.note)
                    evidence.append(
                        f"Timestamp correction: apply +{hours} h from "
                        f"{flag.start_utc:%Y-%m-%d %H:%M}; {corrected:,} weather records are shifted; "
                        "values are unchanged."
                    )
                    limitations.append(
                        "The clock cause is inferred from GPS and the reboot boundary; source data "
                        "are not edited."
                    )
                else:
                    latitude = _parse_gps_latitude(flag.note)
                    evidence.append(
                        "Metadata correction: replace the station latitude with the "
                        f"checksum-valid GPS median{f' ({latitude:.5f})' if latitude is not None else ''}; "
                        "weather values are unaffected."
                    )
                    limitations.append("Metadata correction only; it does not validate weather values.")
            elif flag.channel == "all" and "duplicate" in issue.lower():
                evidence.append(
                    f"De-duplicate: {corrected:,} exact duplicate rows are removed; the first copy is retained."
                )
                limitations.append("Duplicate removal is not an observation correction.")
            elif channel == "pressure_hpa":
                offset = _parse_offset(flag.note)
                evidence.append(
                    f"Apply a constant correction of {offset if offset is not None else 'the stated'} "
                    f"hPa from {flag.start_utc:%Y-%m-%d %H:%M}; {corrected:,} records are corrected "
                    "downstream and the source is untouched."
                )
                limitations.append(
                    "Residual uncertainty is about +/-2.5 hPa and one late-period day is lower; "
                    "independent calibration is still required."
                )
            else:
                evidence.append(f"Documented correction: {issue}; {corrected:,} records affected.")
                limitations.append("Correction is downstream; source data are unchanged.")

    for issue, count in exclude_counts.items():
        if channel == "rh_pct" and "humidity" in issue.lower():
            evidence.append(
                f"{rh_above:,} values exceed 100%; the conservative {count:,}-record "
                "sensor episode is excluded."
            )
            limitations.append(
                "The episode includes readings at 99-100% that are not individually "
                "impossible but sit inside the faulty sensor window."
            )
        elif "missing observations" in issue.lower():
            evidence.append(
                f"{count:,} expected 10-minute slots are absent and excluded; no observations exist."
            )
        else:
            evidence.append(f"{count:,} records excluded for {issue}.")
            if channel == "temp_c":
                limitations.append(
                    "The physical cause of the sentinels/flatline is unknown; remaining "
                    "temperatures are usable."
                )
            elif channel == "rain_mm":
                limitations.append(
                    "A local downpour is not physically impossible, but the network "
                    "contrast and cleaning timing support a debris release."
                )
            elif channel == "wind_kmh":
                limitations.append(
                    "Do not rescale; a compatible anemometer or calibration is required."
                )

    if not evidence:
        evidence.append(f"No validated issue; {usable:,} of {total_expected:,} records usable.")
    if not limitations:
        limitations.append("Heuristic checks only; this is not a calibration certificate.")
    return " ".join(evidence), " ".join(dict.fromkeys(limitations))


def metadata_row(station_id: str, station_flags: pd.DataFrame, clock_rows: int) -> dict:
    meta = station_flags[station_flags["channel"] == "metadata"]
    if meta.empty:
        return {
            "station_id": station_id,
            "channel": "metadata",
            "total_expected_records": 1,
            "usable_records": 1,
            "excluded_records": 0,
            "corrected_records": 0,
            "coverage_pct": 100.0,
            "status": "usable",
            "evidence": "No validated metadata issue.",
            "limitations": "Metadata was checked against GPS where available.",
        }

    evidence: list[str] = []
    limitations: list[str] = []
    for flag in meta.itertuples(index=False):
        if "clock" in flag.issue.lower():
            hours = _parse_hours(flag.note)
            evidence.append(
                f"Timestamp metadata corrected by +{hours} h from {flag.start_utc:%Y-%m-%d %H:%M}; "
                f"{clock_rows:,} weather records are shifted, values unchanged."
            )
            limitations.append("Clock correction is inferred from GPS; source data are not edited.")
        else:
            latitude = _parse_gps_latitude(flag.note)
            evidence.append(
                "Station latitude corrected to the checksum-valid GPS median"
                f"{f' ({latitude:.5f})' if latitude is not None else ''}; weather values unaffected."
            )
            limitations.append("Metadata correction only; weather measurements were not changed.")
    return {
        "station_id": station_id,
        "channel": "metadata",
        "total_expected_records": 1,
        "usable_records": 1,
        "excluded_records": 0,
        "corrected_records": 1,
        "coverage_pct": 100.0,
        "status": "metadata_corrected",
        "evidence": " ".join(evidence),
        "limitations": " ".join(dict.fromkeys(limitations)),
    }


def build(pack_path: Path, flags_path: Path, output: Path) -> pd.DataFrame:
    stations, frames = load_pack(pack_path)
    flags = load_flags(flags_path)
    expected = expected_grid(frames, stations)
    rows: list[dict] = []

    for station_id in stations["station_id"]:
        frame = frames[station_id].copy()
        station_flags = flags[flags["station_id"] == station_id].copy()

        timestamps, shifted_mask = clock_shift(frame, station_flags)
        frame["timestamp_utc"] = timestamps
        frame = frame.assign(_shifted=shifted_mask).sort_values("timestamp_utc").reset_index(drop=True)
        shifted_mask = frame.pop("_shifted")

        duplicate_flags = station_flags[
            (station_flags["channel"] == "all")
            & (station_flags["action"] == "correct")
            & station_flags["issue"].str.contains("duplicate", case=False, na=False)
        ]
        duplicate_rows = int(frame.duplicated().sum()) if not duplicate_flags.empty else 0
        if duplicate_rows:
            keep_index = frame.drop_duplicates().index
            frame = frame.loc[keep_index].reset_index(drop=True)
            shifted_mask = shifted_mask.loc[keep_index].reset_index(drop=True)

        for channel in CHANNELS:
            usable, excluded, corrected, total_expected = compute_counts(
                frame, channel, station_flags, expected, shifted_mask, duplicate_rows
            )
            evidence, limitations = channel_evidence(
                station_id,
                channel,
                frame,
                station_flags,
                usable,
                excluded,
                corrected,
                total_expected,
            )

            has_exclude = bool(
                (
                    station_flags["action"].eq("exclude")
                    & station_flags["channel"].isin([channel, "all"])
                ).any()
            )
            has_keep = bool(
                (
                    station_flags["action"].eq("keep")
                    & station_flags["channel"].isin([channel, "all"])
                ).any()
            )
            has_clock = bool(
                (
                    station_flags["channel"].eq("metadata")
                    & station_flags["action"].eq("correct")
                    & station_flags["issue"].str.contains("clock", case=False, na=False)
                ).any()
            )
            has_duplicate = not duplicate_flags.empty

            if has_keep:
                status = "usable_keep_unverified"
            elif has_exclude:
                status = "partially_usable"
            elif has_clock:
                status = "usable_after_timestamp_correction"
            elif corrected:
                status = "usable_after_correction"
            elif has_duplicate:
                status = "usable_after_deduplication"
            else:
                status = "usable"

            rows.append(
                {
                    "station_id": station_id,
                    "channel": channel,
                    "total_expected_records": total_expected,
                    "usable_records": usable,
                    "excluded_records": excluded,
                    "corrected_records": corrected,
                    "coverage_pct": round(usable / total_expected * 100.0, 2),
                    "status": status,
                    "evidence": evidence,
                    "limitations": limitations,
                }
            )

        clock_rows = int(shifted_mask.sum())
        rows.append(metadata_row(station_id, station_flags, clock_rows))

    result = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Build station/channel usability table.")
    parser.add_argument("--pack", default=".", help="Data-pack folder (contains stations.csv and data/).")
    parser.add_argument("--flags", default="flags.csv", help="Validated flags CSV.")
    parser.add_argument(
        "--output",
        default="Phase_4_Network_Assessment/station_usability.csv",
        help="Output CSV path.",
    )
    args = parser.parse_args()
    result = build(Path(args.pack), Path(args.flags), Path(args.output))
    print(f"Wrote {len(result)} rows to {args.output}")


if __name__ == "__main__":
    main()
