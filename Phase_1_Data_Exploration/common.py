"""Shared read-only helpers for the Phase 1 exploration scripts.

These helpers deliberately do not modify the source pack. Every script writes
only to Phase_1_Data_Exploration/outputs or Phase_1_Data_Exploration/visualizations, both of which are
ignored by Git because they may contain private source data.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "Phase_1_Data_Exploration" / "outputs"
PLOT_DIR = PROJECT_ROOT / "Phase_1_Data_Exploration" / "visualizations"

WEATHER_COLUMNS = [
    "timestamp_utc",
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2",
]
CHANNELS = WEATHER_COLUMNS[1:]
STATION_COLUMNS = [
    "station_id",
    "name",
    "lat",
    "lon",
    "elevation_m",
    "installed",
    "logger_interval_min",
]


# ---------------------------------------------------------------------------
# Pack discovery and loading
# ---------------------------------------------------------------------------


def ensure_output_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    PLOT_DIR.mkdir(parents=True, exist_ok=True)


def resolve_pack(pack: str | Path) -> Path:
    path = Path(pack).expanduser().resolve()
    if not path.is_dir():
        raise SystemExit(f"Data-pack directory not found: {path}")
    required = ["stations.csv", "maintenance_log.md", "data", "gps"]
    missing = [name for name in required if not (path / name).exists()]
    if missing:
        raise SystemExit(
            f"Pack {path} is missing required item(s): {', '.join(missing)}"
        )
    return path


def load_stations(pack: Path) -> pd.DataFrame:
    path = pack / "stations.csv"
    stations = pd.read_csv(path, dtype={"station_id": str})
    missing = [c for c in STATION_COLUMNS if c not in stations.columns]
    if missing:
        raise SystemExit(f"{path} is missing columns: {', '.join(missing)}")
    stations["station_id"] = stations["station_id"].str.strip()
    return stations.set_index("station_id").sort_index()


def station_files(pack: Path, suffix: str) -> list[Path]:
    folder = pack / ("data" if suffix == ".csv" else "gps")
    files = sorted(folder.glob(f"S*{suffix}"))
    if not files:
        raise SystemExit(f"No {suffix} station files found in {folder}")
    return files


def load_weather(pack: Path) -> dict[str, pd.DataFrame]:
    weather: dict[str, pd.DataFrame] = {}
    for path in station_files(pack, ".csv"):
        df = pd.read_csv(path, parse_dates=["timestamp_utc"])
        missing = [c for c in WEATHER_COLUMNS if c not in df.columns]
        if missing:
            raise SystemExit(f"{path} is missing columns: {', '.join(missing)}")
        df = df[WEATHER_COLUMNS].copy()
        df["station_id"] = path.stem
        df = df.sort_values("timestamp_utc", kind="mergesort").reset_index(drop=True)
        weather[path.stem] = df
    return weather


def expected_grid(
    start: pd.Timestamp, end: pd.Timestamp, interval_min: int
) -> pd.DatetimeIndex:
    return pd.date_range(start=start, end=end, freq=f"{int(interval_min)}min")


def infer_interval_min(series: pd.Series) -> int:
    diffs = series.sort_values().diff().dt.total_seconds().div(60).dropna()
    if diffs.empty:
        return 10
    mode = diffs[diffs > 0].mode()
    return int(mode.iloc[0]) if not mode.empty else 10


# ---------------------------------------------------------------------------
# NMEA parsing
# ---------------------------------------------------------------------------


def nmea_to_decimal(value: str, hemisphere: str) -> float | None:
    if not value:
        return None
    try:
        raw = float(value)
    except ValueError:
        return None
    degrees = int(raw // 100)
    minutes = raw - 100 * degrees
    decimal = degrees + minutes / 60.0
    if hemisphere.upper() in {"S", "W"}:
        decimal = -decimal
    return decimal


def checksum_ok(sentence: str) -> bool:
    if not sentence.startswith("$") or "*" not in sentence:
        return False
    body, checksum = sentence[1:].split("*", 1)
    value = 0
    for char in body:
        value ^= ord(char)
    return f"{value:02X}" == checksum.strip()[:2].upper()


def parse_nmea(pack: Path) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for path in station_files(pack, ".nmea"):
        station_id = path.stem
        for line_number, line in enumerate(
            path.read_text(errors="replace").splitlines(), start=1
        ):
            line = line.strip()
            if not line:
                continue
            parts = line.split(",", 1)
            if len(parts) != 2:
                continue
            logger_text, sentence = parts
            try:
                logger_ts = pd.Timestamp(logger_text)
            except ValueError:
                continue
            fields = sentence.split(",")
            sentence_type = fields[0].lstrip("$")
            record: dict[str, Any] = {
                "station_id": station_id,
                "line_number": line_number,
                "logger_ts": logger_ts,
                "sentence_type": sentence_type,
                "checksum_ok": checksum_ok(sentence),
                "status": None,
                "fix": None,
                "lat": None,
                "lon": None,
                "gps_datetime": pd.NaT,
                "nsat": None,
                "hdop": None,
                "alt_m": None,
            }
            if sentence_type == "GPRMC" and len(fields) > 9:
                record["status"] = fields[2]
                record["lat"] = nmea_to_decimal(fields[3], fields[4])
                record["lon"] = nmea_to_decimal(fields[5], fields[6])
                date_text, time_text = fields[9], fields[1]
                if date_text and time_text:
                    try:
                        record["gps_datetime"] = pd.to_datetime(
                            date_text + time_text.split(".")[0],
                            format="%d%m%y%H%M%S",
                        )
                    except ValueError:
                        pass
            elif sentence_type == "GPGGA" and len(fields) > 9:
                record["fix"] = fields[6]
                record["lat"] = nmea_to_decimal(fields[2], fields[3])
                record["lon"] = nmea_to_decimal(fields[4], fields[5])
                record["nsat"] = pd.to_numeric(fields[7], errors="coerce")
                record["hdop"] = pd.to_numeric(fields[8], errors="coerce")
                record["alt_m"] = pd.to_numeric(fields[9], errors="coerce")
            records.append(record)
    return pd.DataFrame(records)


def clock_offsets(nmea: pd.DataFrame) -> pd.DataFrame:
    rmc = nmea[
        (nmea["sentence_type"] == "GPRMC")
        & nmea["gps_datetime"].notna()
        & nmea["logger_ts"].notna()
    ].copy()
    rmc["offset_seconds"] = (
        rmc["logger_ts"] - rmc["gps_datetime"]
    ).dt.total_seconds()
    return rmc


# ---------------------------------------------------------------------------
# Solar geometry (NOAA approximation, adequate for sanity checks)
# ---------------------------------------------------------------------------


def solar_elevation_deg(ts: pd.Timestamp, lat: float, lon: float) -> float:
    """Approximate solar elevation in degrees for a naive UTC timestamp."""
    day_of_year = ts.dayofyear
    hour = ts.hour + ts.minute / 60.0
    gamma = 2.0 * math.pi / 365.0 * (day_of_year - 1 + (hour - 12) / 24)
    equation_of_time = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    declination = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.00148 * math.sin(3 * gamma)
    )
    true_solar_time = hour * 60 + equation_of_time + 4 * lon
    hour_angle = math.radians(true_solar_time / 4 - 180)
    latitude = math.radians(lat)
    sin_elevation = math.sin(latitude) * math.sin(declination) + math.cos(
        latitude
    ) * math.cos(declination) * math.cos(hour_angle)
    return math.degrees(math.asin(max(-1.0, min(1.0, sin_elevation))))


# ---------------------------------------------------------------------------
# Descriptive helpers
# ---------------------------------------------------------------------------


def longest_constant_run(values: pd.Series) -> dict[str, Any] | None:
    array = values.to_numpy()
    if len(array) == 0:
        return None
    best_length = current = 1
    best_start = current_start = 0
    for index in range(1, len(array)):
        if array[index] == array[index - 1]:
            current += 1
        else:
            current = 1
            current_start = index
        if current > best_length:
            best_length = current
            best_start = current_start
    return {
        "length": int(best_length),
        "value": float(array[best_start]),
        "start_index": int(best_start),
        "end_index": int(best_start + best_length - 1),
    }


def missing_runs(
    present: Iterable[pd.Timestamp], start: pd.Timestamp, end: pd.Timestamp, step_min: int
) -> list[tuple[pd.Timestamp, pd.Timestamp, int]]:
    expected = expected_grid(start, end, step_min)
    missing = expected.difference(pd.DatetimeIndex(sorted(set(present))))
    if len(missing) == 0:
        return []
    runs: list[tuple[pd.Timestamp, pd.Timestamp, int]] = []
    run_start = previous = missing[0]
    count = 1
    for timestamp in missing[1:]:
        if (timestamp - previous).total_seconds() == step_min * 60:
            count += 1
        else:
            runs.append((run_start, previous, count))
            run_start = timestamp
            count = 1
        previous = timestamp
    runs.append((run_start, previous, count))
    return runs


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=str)


def markdown_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |"]
    lines.append("|" + "|".join("---" for _ in columns) + "|")
    for row in rows:
        lines.append(
            "| " + " | ".join(str(row.get(column, "")) for column in columns) + " |"
        )
    return "\n".join(lines)


def safe_station_id(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", path.stem)
