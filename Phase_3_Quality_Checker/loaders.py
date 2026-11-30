"""Input discovery and parsing for the Phase 3 checker.

The original pack is read-only. This module only opens files for reading.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

WEATHER_REQUIRED = [
    "timestamp_utc",
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2",
]
STATION_REQUIRED = ["station_id", "lat", "lon", "elevation_m", "logger_interval_min"]
NOTE_PATTERN = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2})\s+(?P<station>\S+)\s+(?P<text>.+)$"
)


class PackError(RuntimeError):
    """Raised when the input pack cannot be interpreted safely."""


def to_utc_naive(value: object) -> pd.Timestamp:
    """Convert a timestamp-like value to naive UTC (the pack convention)."""
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)
    return timestamp


@dataclass
class PackData:
    root: Path
    stations: pd.DataFrame
    raw_weather: dict[str, pd.DataFrame]
    nmea: pd.DataFrame
    maintenance: pd.DataFrame
    parse_errors: dict[str, int] = field(default_factory=dict)

    @property
    def station_ids(self) -> list[str]:
        return sorted(self.raw_weather)


def _require_files(pack: Path) -> None:
    if not pack.is_dir():
        raise PackError(f"Data-pack directory not found: {pack}")
    if not (pack / "stations.csv").is_file():
        raise PackError(f"Missing required station metadata: {pack / 'stations.csv'}")
    if not (pack / "data").is_dir():
        raise PackError(f"Missing required weather directory: {pack / 'data'}")
    if not list((pack / "data").glob("*.csv")):
        raise PackError(f"No weather CSV files found in {pack / 'data'}")


def load_stations(pack: Path) -> pd.DataFrame:
    path = pack / "stations.csv"
    try:
        frame = pd.read_csv(path, dtype={"station_id": str})
    except Exception as exc:  # pragma: no cover - pandas error text is platform-specific
        raise PackError(f"Could not read {path}: {exc}") from exc
    missing = [column for column in STATION_REQUIRED if column not in frame.columns]
    if missing:
        raise PackError(f"{path} is missing required columns: {', '.join(missing)}")
    frame["station_id"] = frame["station_id"].astype(str).str.strip()
    if frame["station_id"].duplicated().any():
        duplicates = frame.loc[frame["station_id"].duplicated(), "station_id"].tolist()
        raise PackError(f"Duplicate station_id values in {path}: {duplicates}")
    for column in ["lat", "lon", "elevation_m", "logger_interval_min"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    if frame[["lat", "lon", "elevation_m", "logger_interval_min"]].isna().any().any():
        raise PackError(f"{path} contains non-numeric coordinates or intervals")
    return frame.set_index("station_id").sort_index()


def load_weather_file(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_csv(path)
    except Exception as exc:  # pragma: no cover
        raise PackError(f"Could not read {path}: {exc}") from exc
    missing = [column for column in WEATHER_REQUIRED if column not in frame.columns]
    if missing:
        raise PackError(f"{path} is missing required columns: {', '.join(missing)}")
    frame = frame[WEATHER_REQUIRED].copy()
    try:
        parsed = pd.to_datetime(frame["timestamp_utc"], errors="raise", utc=True)
        frame["timestamp_utc"] = parsed.dt.tz_localize(None)
    except Exception as exc:
        raise PackError(f"Invalid timestamp in {path}: {exc}") from exc
    for column in WEATHER_REQUIRED[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["station_id"] = path.stem
    if frame["timestamp_utc"].isna().any():
        raise PackError(f"{path} contains missing timestamps")
    return frame


def load_weather(pack: Path, stations: pd.DataFrame) -> dict[str, pd.DataFrame]:
    files = sorted((pack / "data").glob("*.csv"))
    by_station = {path.stem: path for path in files}
    missing = [station for station in stations.index if station not in by_station]
    if missing:
        raise PackError(f"No weather CSV for station(s): {', '.join(missing)}")
    raw: dict[str, pd.DataFrame] = {}
    for station_id in stations.index:
        raw[station_id] = load_weather_file(by_station[station_id])
    return raw


def checksum_ok(sentence: str) -> bool:
    if not sentence.startswith("$") or "*" not in sentence:
        return False
    body, checksum = sentence[1:].split("*", 1)
    value = 0
    for character in body:
        value ^= ord(character)
    return f"{value:02X}" == checksum.strip()[:2].upper()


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


def parse_nmea(pack: Path, station_ids: list[str]) -> tuple[pd.DataFrame, dict[str, int]]:
    records: list[dict[str, Any]] = []
    parse_errors: dict[str, int] = {}
    for station_id in station_ids:
        path = pack / "gps" / f"{station_id}.nmea"
        if not path.is_file():
            continue
        for line_number, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
        ):
            line = line.strip()
            if not line:
                continue
            parts = line.split(",", 1)
            if len(parts) != 2:
                parse_errors[station_id] = parse_errors.get(station_id, 0) + 1
                continue
            try:
                logger_ts = to_utc_naive(parts[0])
            except (ValueError, TypeError):
                parse_errors[station_id] = parse_errors.get(station_id, 0) + 1
                continue
            sentence = parts[1]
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
                        parse_errors[station_id] = parse_errors.get(station_id, 0) + 1
            elif sentence_type == "GPGGA" and len(fields) > 9:
                record["fix"] = fields[6]
                record["lat"] = nmea_to_decimal(fields[2], fields[3])
                record["lon"] = nmea_to_decimal(fields[4], fields[5])
                record["nsat"] = pd.to_numeric(fields[7], errors="coerce")
                record["hdop"] = pd.to_numeric(fields[8], errors="coerce")
                record["alt_m"] = pd.to_numeric(fields[9], errors="coerce")
            records.append(record)
    if not records:
        return pd.DataFrame(), parse_errors
    return pd.DataFrame(records), parse_errors


def load_maintenance(pack: Path) -> pd.DataFrame:
    path = pack / "maintenance_log.md"
    if not path.is_file():
        return pd.DataFrame(columns=["date", "station_id", "note"])
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = NOTE_PATTERN.match(line.strip())
        if not match:
            continue
        rows.append(
            {
                "date": pd.Timestamp(match.group("date")),
                "station_id": match.group("station").strip(),
                "note": match.group("text").strip(),
            }
        )
    return pd.DataFrame(rows)


def load_pack(path: str | Path) -> PackData:
    root = Path(path).expanduser().resolve()
    _require_files(root)
    stations = load_stations(root)
    raw_weather = load_weather(root, stations)
    nmea, parse_errors = parse_nmea(root, list(stations.index))
    maintenance = load_maintenance(root)
    return PackData(
        root=root,
        stations=stations,
        raw_weather=raw_weather,
        nmea=nmea,
        maintenance=maintenance,
        parse_errors=parse_errors,
    )


def infer_interval_min(series: pd.Series, default: int = 10) -> int:
    diffs = series.sort_values().diff().dt.total_seconds().div(60).dropna()
    if diffs.empty:
        return default
    modes = diffs[diffs > 0].mode()
    return int(modes.iloc[0]) if not modes.empty else default


def expected_grid(start: pd.Timestamp, end: pd.Timestamp, step_min: int) -> pd.DatetimeIndex:
    return pd.date_range(start=start, end=end, freq=f"{int(step_min)}min")


def missing_runs(
    present: pd.DatetimeIndex, start: pd.Timestamp, end: pd.Timestamp, step_min: int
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


def circular_mean_deg(degrees: pd.Series) -> float:
    values = pd.to_numeric(degrees, errors="coerce").dropna()
    if values.empty:
        return float("nan")
    radians = np.deg2rad(values.to_numpy(dtype=float))
    return float(np.rad2deg(np.arctan2(np.sin(radians).mean(), np.cos(radians).mean())) % 360)


def circular_difference_deg(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)
