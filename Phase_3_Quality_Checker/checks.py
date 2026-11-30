"""Generic, evidence-based checks for the Phase 3 checker.

Every rule below is stated in terms of the data and a documented threshold.
No station identifier, timestamp, or expected answer from the supplied pack
is hard-coded.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

try:
    from .loaders import (
        PackData,
        circular_difference_deg,
        circular_mean_deg,
        infer_interval_min,
        missing_runs,
    )
    from .models import Flag, format_timestamp, sort_flags
except ImportError:  # running as a script / with the package directory on sys.path
    from loaders import (
        PackData,
        circular_difference_deg,
        circular_mean_deg,
        infer_interval_min,
        missing_runs,
    )
    from models import Flag, format_timestamp, sort_flags

# Hard physical / logger-sentinel values. These are not weather thresholds:
# they are common fixed sentinel outputs from inexpensive loggers.
TEMP_SENTINELS = {-40.0, 85.0}
RH_PHYSICAL_MAX = 100.0
PRESSURE_STEP_HPA = 4.0
WIND_LOW_RATIO = 0.5
WIND_PRE_RATIO = 0.7
RAIN_DAILY_TOTAL_MM = 20.0
RAIN_NETWORK_MEDIAN_MM = 1.0
GHI_HIGH_RATIO = 1.05
WEATHER_CHANNELS = [
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2",
]


def _series(df: pd.DataFrame, channel: str) -> pd.Series:
    """Return a timestamp-indexed channel series, merging duplicate stamps."""
    return (
        df.set_index("timestamp_utc")[channel]
        .groupby(level=0)
        .median()
        .sort_index()
    )


def _network_series(weather: dict[str, pd.DataFrame], channel: str, exclude: str | None = None) -> pd.Series:
    columns = []
    for station_id, df in weather.items():
        if station_id == exclude:
            continue
        series = _series(df, channel).rename(station_id)
        if not series.empty:
            columns.append(series)
    if not columns:
        return pd.Series(dtype=float)
    return pd.concat(columns, axis=1).median(axis=1, skipna=True)


def _mask_runs(mask: pd.Series, interval_min: int) -> list[tuple[pd.Timestamp, pd.Timestamp, int]]:
    """Group True timestamps into consecutive runs at the expected cadence."""
    timestamps = list(mask[mask].index.sort_values())
    if not timestamps:
        return []
    runs = []
    run_start = previous = timestamps[0]
    count = 1
    for timestamp in timestamps[1:]:
        if (timestamp - previous).total_seconds() == interval_min * 60:
            count += 1
        else:
            runs.append((run_start, previous, count))
            run_start = timestamp
            count = 1
        previous = timestamp
    runs.append((run_start, previous, count))
    return runs


def _cluster_timestamps(
    timestamps: pd.DatetimeIndex, max_gap_min: float
) -> list[tuple[pd.Timestamp, pd.Timestamp, int]]:
    """Cluster intermittently repeated events separated by short gaps.

    This is used for humidity saturation, where a value of exactly 100 % can
    sit between 101 % samples and split a single physical episode into many
    small runs.
    """
    ordered = pd.DatetimeIndex(sorted(set(timestamps)))
    if len(ordered) == 0:
        return []
    clusters = []
    start = previous = ordered[0]
    count = 1
    for timestamp in ordered[1:]:
        gap_min = (timestamp - previous).total_seconds() / 60.0
        if gap_min <= max_gap_min:
            count += 1
        else:
            clusters.append((start, previous, count))
            start = timestamp
            count = 1
        previous = timestamp
    clusters.append((start, previous, count))
    return clusters


def _interval_for(pack: PackData, station_id: str) -> int:
    try:
        declared = int(round(float(pack.stations.loc[station_id, "logger_interval_min"])))
    except (KeyError, TypeError, ValueError):
        declared = 10
    if declared > 0:
        return declared
    return infer_interval_min(pack.raw_weather[station_id]["timestamp_utc"])


def _hours(start: pd.Timestamp, end: pd.Timestamp, interval_min: int) -> float:
    return ((end - start).total_seconds() + interval_min * 60) / 3600.0


def _note_value(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _maintenance_clause(pack: PackData, station_id: str, when: pd.Timestamp) -> str:
    """Return a short, clearly attributed maintenance-note clause if nearby."""
    notes = pack.maintenance
    if notes.empty or "date" not in notes.columns:
        return ""
    station_notes = notes[notes["station_id"] == station_id].copy()
    if station_notes.empty:
        return ""
    differences = (pd.to_datetime(station_notes["date"]) - pd.Timestamp(when).normalize()).dt.days.abs()
    nearby = station_notes[differences <= 1]
    if nearby.empty:
        return ""
    row = nearby.iloc[0]
    return f"; maintenance note {pd.Timestamp(row['date']).date()} records relevant site work"


def correct_clock(pack: PackData) -> tuple[dict[str, pd.DataFrame], list[Flag]]:
    """Detect and correct a whole-hour logger clock offset from valid RMC data.

    Only timestamps are changed. Values and row order are preserved. The cut
    point is the first backward jump in the raw weather file, which is the
    reboot boundary visible without relying on a station-specific date.
    """
    weather = {
        station_id: df.copy().sort_values("timestamp_utc").reset_index(drop=True)
        for station_id, df in pack.raw_weather.items()
    }
    flags: list[Flag] = []
    nmea = pack.nmea
    if nmea.empty:
        return weather, flags

    for station_id, raw in pack.raw_weather.items():
        valid = nmea[
            (nmea["station_id"] == station_id)
            & nmea["checksum_ok"]
            & (nmea["sentence_type"] == "GPRMC")
            & (nmea["status"] == "A")
            & nmea["gps_datetime"].notna()
        ].copy()
        if len(valid) < 3:
            continue
        offsets = (valid["gps_datetime"] - valid["logger_ts"]).dt.total_seconds()
        shifted = offsets[offsets.abs() >= 3600]
        if len(shifted) < 3:
            continue
        shift_seconds = float(shifted.median())
        shift_seconds = round(shift_seconds / 60.0) * 60.0
        if abs(shift_seconds) < 3600:
            continue

        anchor_index = shifted.index[0]
        anchor = pd.Timestamp(valid.loc[anchor_index, "logger_ts"])
        ordered = raw.reset_index(drop=True)
        diffs = ordered["timestamp_utc"].diff().dt.total_seconds()
        backward = diffs[diffs < 0]
        if not backward.empty:
            cut_pos = int(backward.index[0])
        else:
            # A forward-only clock jump has no overlap. Use the first row at
            # or after the first shifted GPS-anchor logger timestamp.
            candidates = ordered.index[ordered["timestamp_utc"] >= anchor]
            if len(candidates) == 0:
                continue
            cut_pos = int(candidates[0])

        corrected = ordered.copy()
        corrected.loc[cut_pos:, "timestamp_utc"] = (
            corrected.loc[cut_pos:, "timestamp_utc"] + pd.Timedelta(seconds=shift_seconds)
        )
        corrected = corrected.sort_values("timestamp_utc").reset_index(drop=True)
        before_unique = ordered["timestamp_utc"].nunique()
        after_unique = corrected["timestamp_utc"].nunique()
        if after_unique < before_unique:
            continue

        weather[station_id] = corrected
        cut_time = pd.Timestamp(ordered.loc[cut_pos, "timestamp_utc"])
        anchor_time = anchor
        anchor_gps = pd.Timestamp(valid.loc[anchor_index, "gps_datetime"])
        hours = shift_seconds / 3600.0
        sign = "+" if hours > 0 else ""
        flags.append(
            Flag(
                station_id=station_id,
                channel="metadata",
                start_utc=cut_time,
                end_utc=corrected["timestamp_utc"].max(),
                issue="logger clock offset after reboot",
                action="correct",
                note=(
                    f"First post-reboot valid GPRMC is logged {format_timestamp(anchor_time)} "
                    f"but carries GPS {format_timestamp(anchor_gps)}; apply {sign}{_note_value(hours)} h "
                    f"to timestamps from {format_timestamp(cut_time)} onward, leaving values unchanged"
                    + _maintenance_clause(pack, station_id, cut_time)
                    + "."
                ),
                confidence="high",
            )
        )
    return weather, flags


def check_coverage(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    if not weather:
        return flags
    global_start = min(df["timestamp_utc"].min() for df in weather.values())
    global_end = max(df["timestamp_utc"].max() for df in weather.values())
    for station_id, df in weather.items():
        interval = _interval_for(pack, station_id)
        present = pd.DatetimeIndex(df["timestamp_utc"].unique())
        for start, end, count in missing_runs(present, global_start, global_end, interval):
            if count < 12:
                continue
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="all",
                    start_utc=start,
                    end_utc=end,
                    issue="missing observations",
                    action="exclude",
                    note=(
                        f"{count} consecutive {interval}-minute slots are absent "
                        f"({_hours(start, end, interval):.1f} h); no observations exist to use."
                    ),
                    confidence="high",
                )
            )
    return flags


def check_missing_values(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        interval = _interval_for(pack, station_id)
        for channel in WEATHER_CHANNELS:
            series = _series(df, channel)
            if series.empty or not series.isna().any():
                continue
            for start, end, count in _mask_runs(series.isna(), interval):
                if count < 3:
                    continue
                flags.append(
                    Flag(
                        station_id=station_id,
                        channel=channel,
                        start_utc=start,
                        end_utc=end,
                        issue="missing sensor values",
                        action="exclude",
                        note=(
                            f"{count} consecutive {channel} values are missing; "
                            "no measurement exists for this period, so exclude it without imputation."
                        ),
                        confidence="high",
                    )
                )
    return flags


def check_duplicates(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        interval = _interval_for(pack, station_id)
        duplicated = df[df["timestamp_utc"].duplicated(keep=False)].copy()
        if duplicated.empty:
            continue
        duplicated_times = pd.DatetimeIndex(sorted(duplicated["timestamp_utc"].unique()))
        runs = _mask_runs(pd.Series(True, index=duplicated_times), interval)
        exact_extra = int(df.duplicated().sum())
        for start, end, _ in runs:
            block = df[(df["timestamp_utc"] >= start) & (df["timestamp_utc"] <= end)]
            extra = len(block) - block["timestamp_utc"].nunique()
            if extra <= 0:
                continue
            exact = exact_extra > 0 and len(block[block.duplicated(keep="first")]) == extra
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="all",
                    start_utc=start,
                    end_utc=end,
                    issue="duplicate timestamps",
                    action="correct" if exact else "exclude",
                    note=(
                        f"{extra} extra row(s) repeat existing timestamps"
                        + (" exactly; retain the first copy and drop the exact repeats." if exact else "; keep the first copy and exclude the ambiguous duplicate rows.")
                    ),
                    confidence="high" if exact else "medium",
                )
            )
    return flags


def check_metadata(pack: PackData, weather: dict[str, pd.DataFrame]) -> list[Flag]:
    flags: list[Flag] = []
    nmea = pack.nmea
    if nmea.empty:
        return flags
    for station_id in sorted(weather):
        rows = nmea[
            (nmea["station_id"] == station_id)
            & nmea["checksum_ok"]
            & (
                ((nmea["sentence_type"] == "GPRMC") & (nmea["status"] == "A"))
                | ((nmea["sentence_type"] == "GPGGA") & (~nmea["fix"].isin(["0", "", None])))
            )
            & nmea["lat"].notna()
            & nmea["lon"].notna()
        ]
        if len(rows) < 3:
            continue
        gps_lat = float(rows["lat"].median())
        gps_lon = float(rows["lon"].median())
        meta_lat = float(pack.stations.loc[station_id, "lat"])
        meta_lon = float(pack.stations.loc[station_id, "lon"])
        lat_diff = abs(gps_lat - meta_lat)
        lon_diff = abs(gps_lon - meta_lon)
        if lat_diff <= 0.01 and lon_diff <= 0.01:
            continue
        start = weather[station_id]["timestamp_utc"].min()
        end = weather[station_id]["timestamp_utc"].max()
        parts = []
        if lat_diff > 0.01:
            parts.append(
                f"latitude {meta_lat:.5f} differs from checksum-valid GPS median {gps_lat:.5f} "
                f"by {lat_diff:.5f} deg (~{lat_diff * 111:.1f} km)"
            )
        if lon_diff > 0.01:
            parts.append(
                f"longitude {meta_lon:.5f} differs from checksum-valid GPS median {gps_lon:.5f} "
                f"by {lon_diff:.5f} deg"
            )
        if not parts:
            continue
        flags.append(
            Flag(
                station_id=station_id,
                channel="metadata",
                start_utc=start,
                end_utc=end,
                issue="station metadata does not match GPS",
                action="correct",
                note=(
                    "Metadata " + " and ".join(parts)
                    + "; replace the affected metadata coordinate(s) with the GPS median, keeping weather values unchanged."
                ),
                confidence="high",
            )
        )
    return flags


def check_temperature(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        interval = _interval_for(pack, station_id)
        series = _series(df, "temp_c").dropna()
        if series.empty:
            continue
        network = _network_series(weather, "temp_c", exclude=station_id)

        # Isolated logger sentinels. A sentinel surrounded by equally extreme
        # values is treated as a possible real cold/warm event, not a spike.
        previous = series.shift(1)
        following = series.shift(-1)
        for timestamp, value in series.items():
            if float(value) not in TEMP_SENTINELS:
                continue
            neighbours = [previous.get(timestamp), following.get(timestamp)]
            neighbours = [float(v) for v in neighbours if pd.notna(v)]
            if any(abs(v - float(value)) < 10.0 for v in neighbours):
                continue
            if timestamp in network.index and pd.notna(network.loc[timestamp]):
                if abs(float(network.loc[timestamp]) - float(value)) < 10.0:
                    continue
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="temp_c",
                    start_utc=timestamp,
                    end_utc=timestamp,
                    issue="impossible temperature sentinel",
                    action="exclude",
                    note=(
                        f"Single value {float(value):.1f} deg C is isolated from neighbouring "
                        "temperatures and matches a common logger sentinel; exclude this record only."
                    ),
                    confidence="high",
                )
            )

        # Stuck sensor: many exactly equal values spanning at least six hours
        # while the rest of the network experienced a substantial change.
        group_ids = (series != series.shift()).cumsum()
        minimum = max(36, int(round(6 * 60 / interval)))
        for _, group in series.groupby(group_ids):
            if len(group) < minimum or group.nunique() != 1:
                continue
            start, end = group.index[0], group.index[-1]
            if (end - start).total_seconds() > interval * 60 * (len(group) + 2):
                continue
            network_window = network.loc[start:end].dropna()
            if len(network_window) < 3 or (network_window.max() - network_window.min()) < 5.0:
                continue
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="temp_c",
                    start_utc=start,
                    end_utc=end,
                    issue="stuck temperature sensor",
                    action="exclude",
                    note=(
                        f"{len(group)} consecutive values are exactly {_note_value(float(group.iloc[0]))} deg C "
                        f"({_hours(start, end, interval):.1f} h) while the network range was "
                        f"{network_window.max() - network_window.min():.1f} deg C; exclude the period."
                    ),
                    confidence="high",
                )
            )
    return flags


def check_humidity(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        interval = _interval_for(pack, station_id)
        series = _series(df, "rh_pct").dropna()
        if series.empty:
            continue
        mask = series > RH_PHYSICAL_MAX
        clusters = _cluster_timestamps(
            pd.DatetimeIndex(series[mask].index),
            max_gap_min=max(90.0, interval * 6.0),
        )
        for start, end, count in clusters:
            if count < 3:
                continue
            values = series.loc[start:end]
            above = values[values > RH_PHYSICAL_MAX]
            value_text = (
                f"{above.min():.0f} %"
                if above.min() == above.max()
                else f"{above.min():.0f}-{above.max():.0f} %"
            )
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="rh_pct",
                    start_utc=start,
                    end_utc=end,
                    issue="relative humidity above 100 %",
                    action="exclude",
                    note=(
                        f"{count} values are {value_text}, above physical saturation; "
                        "exclude the affected period without capping or inventing replacements."
                    ),
                    confidence="high",
                )
            )
    return flags


def check_pressure(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        series = _series(df, "pressure_hpa").dropna()
        if len(series) < 20:
            continue
        difference = series.diff()
        if difference.abs().max() < PRESSURE_STEP_HPA:
            continue
        jump_time = difference.abs().idxmax()
        jump_value = float(difference.loc[jump_time])
        before = series.loc[:jump_time].iloc[:-1]
        after = series.loc[jump_time:]
        if len(before) < 6 or len(after) < 6:
            continue
        network = _network_series(weather, "pressure_hpa", exclude=station_id)
        if network.empty:
            continue
        pre_relative = (series - network).loc[before.index].dropna()
        post_relative = (series - network).loc[after.index].dropna()
        if len(pre_relative) < 6 or len(post_relative) < 6:
            continue
        pre_median = float(pre_relative.median())
        post_median = float(post_relative.median())
        offset = post_median - pre_median
        if abs(offset) < 3.0:
            continue
        direction = "Subtract" if offset > 0 else "Add"
        flags.append(
            Flag(
                station_id=station_id,
                channel="pressure_hpa",
                start_utc=jump_time,
                end_utc=series.index[-1],
                issue="pressure offset after sensor change",
                action="correct",
                note=(
                    f"Network-relative median changes from {pre_median:+.1f} to {post_median:+.1f} hPa "
                    f"at {format_timestamp(jump_time)} (own step {jump_value:+.1f} hPa); "
                    f"{direction.lower()} {abs(offset):.1f} hPa from that time onward, leaving the source untouched"
                    + _maintenance_clause(pack, station_id, jump_time)
                    + "."
                ),
                confidence="medium-high",
            )
        )
    return flags


def check_wind(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        interval = _interval_for(pack, station_id)
        speed = _series(df, "wind_kmh").dropna()
        network = _network_series(weather, "wind_kmh", exclude=station_id)
        if speed.empty or network.empty:
            continue
        usable = network >= 0.5
        ratio = (speed / network)[usable].dropna()
        if len(ratio) < 100:
            continue
        rolling = ratio.rolling(6, min_periods=4).median()
        runs = _mask_runs(rolling < WIND_LOW_RATIO, interval)
        for run_start, run_end, count in runs:
            if count < 12:
                continue
            # Move back to the first raw low sample that precedes the rolling
            # confirmation, so the reported onset is the actual change point.
            onset = run_start
            position = ratio.index.get_loc(run_start)
            while position > 0:
                previous_time = ratio.index[position - 1]
                if (onset - previous_time).total_seconds() > interval * 60 * 1.5:
                    break
                if ratio.loc[previous_time] >= WIND_LOW_RATIO:
                    break
                onset = previous_time
                position -= 1
            pre = ratio.loc[onset - pd.Timedelta(hours=6) : onset].dropna()
            post = ratio.loc[onset:].dropna()
            if len(pre) < 12 or len(post) < 12:
                continue
            if (post.index[-1] - onset).total_seconds() < 48 * 3600:
                continue
            if pre.median() < WIND_PRE_RATIO or post.median() >= WIND_LOW_RATIO:
                continue
            if ratio.loc[onset : onset + pd.Timedelta(days=3)].median() >= WIND_LOW_RATIO:
                continue
            direction = _series(df, "wind_dir_deg").dropna()
            pre_direction = direction.loc[onset - pd.Timedelta(hours=6) : onset]
            post_direction = direction.loc[onset:]
            direction_note = ""
            if len(pre_direction) >= 6 and len(post_direction) >= 6:
                difference = circular_difference_deg(
                    circular_mean_deg(pre_direction), circular_mean_deg(post_direction)
                )
                direction_note = (
                    f"; wind direction is essentially unchanged (circular-mean difference {difference:.0f} deg)"
                    if difference <= 30
                    else f"; wind direction also shifts by {difference:.0f} deg"
                )
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="wind_kmh",
                    start_utc=onset,
                    end_utc=ratio.index[-1],
                    issue="wind speed biased low after sensor change",
                    action="exclude",
                    note=(
                        f"Speed relative to the network median falls from {pre.median():.2f} to "
                        f"{post.median():.2f} after {format_timestamp(onset)} and stays low; "
                        f"exclude wind speed, do not rescale{direction_note}"
                        + _maintenance_clause(pack, station_id, onset)
                        + "."
                    ),
                    confidence="high",
                )
            )
            break
    return flags


def check_rain(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        series = _series(df, "rain_mm").dropna()
        if series.empty:
            continue
        daily = series.resample("1D").sum(min_count=1)
        other_daily = []
        for other_id, other_df in weather.items():
            if other_id == station_id:
                continue
            other = _series(other_df, "rain_mm").resample("1D").sum(min_count=1)
            if not other.empty:
                other_daily.append(other.rename(other_id))
        if not other_daily:
            continue
        network_daily = pd.concat(other_daily, axis=1)
        for day, total in daily.items():
            if pd.isna(total) or total < RAIN_DAILY_TOTAL_MM:
                continue
            others = network_daily.loc[day].dropna()
            if others.empty:
                continue
            network_median = float(others.median())
            if network_median > RAIN_NETWORK_MEDIAN_MM:
                continue
            if total < max(RAIN_DAILY_TOTAL_MM, 10.0 * max(network_median, 0.2)):
                continue
            day_rows = series.loc[day : day + pd.Timedelta(days=1) - pd.Timedelta(minutes=1)]
            tips = day_rows[day_rows >= 2.0]
            if tips.empty:
                continue
            flags.append(
                Flag(
                    station_id=station_id,
                    channel="rain_mm",
                    start_utc=tips.index.min(),
                    end_utc=tips.index.max(),
                    issue="false rainfall from blocked gauge",
                    action="exclude",
                    note=(
                        f"Daily total {total:.1f} mm versus a network median of {network_median:.1f} mm; "
                        f"{len(tips)} tips of {tips.min():.1f}-{tips.max():.1f} mm are inconsistent with the network"
                        + _maintenance_clause(pack, station_id, tips.index.min())
                        + "."
                    ),
                    confidence="medium-high",
                )
            )
            break
    return flags


def check_ghi(weather: dict[str, pd.DataFrame], pack: PackData) -> list[Flag]:
    flags: list[Flag] = []
    for station_id, df in weather.items():
        series = _series(df, "ghi_wm2").dropna()
        network = _network_series(weather, "ghi_wm2", exclude=station_id)
        if series.empty or network.empty:
            continue
        daytime = network >= 50.0
        ratio = (series / network)[daytime].dropna()
        if len(ratio) < 100:
            continue
        median_ratio = float(ratio.median())
        spikes = int(((series.diff() > 250.0) & (series.diff(-1) < -250.0)).sum())
        if median_ratio < GHI_HIGH_RATIO or spikes > 0:
            continue
        elevation = float(pack.stations.loc[station_id, "elevation_m"])
        flags.append(
            Flag(
                station_id=station_id,
                channel="ghi_wm2",
                start_utc=series.index.min(),
                end_utc=series.index.max(),
                issue="high irradiance retained as plausible site signal",
                action="keep",
                note=(
                    f"Daytime median is {median_ratio:.2f}x the network median, station elevation is "
                    f"{elevation:.0f} m, and no isolated >250 W/m2 spikes were found; retain the measurements."
                ),
                confidence="medium",
            )
        )
    return flags


def analyze(pack: PackData) -> list[Flag]:
    """Run every check and return deduplicated, sorted flags."""
    weather, flags = correct_clock(pack)
    flags.extend(check_coverage(weather, pack))
    flags.extend(check_missing_values(weather, pack))
    flags.extend(check_duplicates(weather, pack))
    flags.extend(check_metadata(pack, weather))
    flags.extend(check_temperature(weather, pack))
    flags.extend(check_humidity(weather, pack))
    flags.extend(check_pressure(weather, pack))
    flags.extend(check_wind(weather, pack))
    flags.extend(check_rain(weather, pack))
    flags.extend(check_ghi(weather, pack))

    # Keep one row per station/channel/window/issue. This prevents a rule from
    # emitting the same incident twice while preserving distinct components.
    unique: dict[tuple, Flag] = {}
    for flag in flags:
        key = (
            flag.station_id,
            flag.channel,
            flag.start_utc,
            flag.end_utc,
            flag.issue,
        )
        unique[key] = flag
    return sort_flags(list(unique.values()))


def write_flags(flags: Iterable[Flag], output: Path) -> Path:
    rows = [flag.as_row() for flag in flags]
    frame = pd.DataFrame(rows, columns=["station_id", "channel", "start_utc", "end_utc", "issue", "action", "note"])
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    return output
