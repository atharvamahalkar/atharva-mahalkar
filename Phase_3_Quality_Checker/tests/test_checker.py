"""Tests for the Phase 3 checker, including a clearly synthetic pack."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from Phase_3_Quality_Checker.checks import _cluster_timestamps, _mask_runs, correct_clock
from Phase_3_Quality_Checker.loaders import PackData, PackError, checksum_ok, nmea_to_decimal
from Phase_3_Quality_Checker.main import run

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_pack"


def test_synthetic_pack_detects_expected_issues(tmp_path: Path) -> None:
    output = tmp_path / "flags.csv"
    destination, count = run(FIXTURE, output)
    assert destination == output
    assert output.is_file()

    flags = pd.read_csv(output)
    assert list(flags.columns) == [
        "station_id",
        "channel",
        "start_utc",
        "end_utc",
        "issue",
        "action",
        "note",
    ]
    assert count == 8
    assert set(flags["action"]).issubset({"exclude", "correct", "keep"})
    assert flags["start_utc"].str.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$").all()
    assert flags["end_utc"].str.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$").all()
    assert not flags["note"].isna().any()

    found = {
        (row.station_id, row.channel, row.issue, row.action)
        for row in flags.itertuples()
    }
    assert ("S01", "ghi_wm2", "high irradiance retained as plausible site signal", "keep") in found
    assert ("S02", "metadata", "station metadata does not match GPS", "correct") in found
    assert ("S02", "rh_pct", "relative humidity above 100 %", "exclude") in found
    assert ("S02", "temp_c", "impossible temperature sentinel", "exclude") in found
    assert ("S02", "pressure_hpa", "pressure offset after sensor change", "correct") in found
    assert ("S02", "all", "missing observations", "exclude") in found
    assert ("S02", "all", "duplicate timestamps", "correct") in found
    assert ("S03", "wind_dir_deg", "missing sensor values", "exclude") in found

    pressure = flags[flags["channel"] == "pressure_hpa"].iloc[0]
    assert pressure["start_utc"] == "2025-05-02 00:00"
    assert "subtract 5.0 hpa" in pressure["note"].lower()

    gap = flags[(flags["channel"] == "all") & (flags["issue"] == "missing observations")].iloc[0]
    assert gap["start_utc"] == "2025-05-01 18:00"
    assert gap["end_utc"] == "2025-05-01 20:50"


def test_default_output_is_current_working_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    destination, count = run(FIXTURE)
    assert destination == tmp_path / "flags.csv"
    assert destination.is_file()
    assert count == 8


def test_invalid_pack_has_actionable_error(tmp_path: Path) -> None:
    empty = tmp_path / "empty_pack"
    empty.mkdir()
    with pytest.raises(PackError, match="stations.csv"):
        run(empty)


def test_mask_runs_groups_at_expected_cadence() -> None:
    index = pd.date_range("2025-01-01 00:00", periods=5, freq="10min")
    mask = pd.Series([True, True, False, True, True], index=index)
    runs = _mask_runs(mask, 10)
    assert runs == [
        (index[0], index[1], 2),
        (index[3], index[4], 2),
    ]


def test_cluster_timestamps_bridges_short_gaps() -> None:
    index = pd.DatetimeIndex(
        [
            "2025-01-01 00:00",
            "2025-01-01 00:10",
            "2025-01-01 01:20",
            "2025-01-01 01:30",
        ]
    )
    clusters = _cluster_timestamps(index, max_gap_min=90)
    assert clusters == [(pd.Timestamp("2025-01-01 00:00"), pd.Timestamp("2025-01-01 01:30"), 4)]


def test_nmea_checksum_and_coordinate_conversion() -> None:
    body = "GPRMC,231000,A,4012.000,N,10512.000,W,000.0,000.0,020525,,,A"
    value = 0
    for character in body:
        value ^= ord(character)
    sentence = f"${body}*{value:02X}"
    assert checksum_ok(sentence)
    assert not checksum_ok(sentence[:-2] + "00")
    assert nmea_to_decimal("4012.000", "N") == pytest.approx(40.2)
    assert nmea_to_decimal("10512.000", "W") == pytest.approx(-105.2)


def test_clock_correction_uses_first_backward_jump(tmp_path: Path) -> None:
    raw = pd.DataFrame(
        {
            "timestamp_utc": pd.to_datetime(
                [
                    "2025-03-01 00:00",
                    "2025-03-01 01:00",
                    "2025-03-01 00:10",
                    "2025-03-01 00:20",
                    "2025-03-01 00:30",
                ]
            )
        }
    )
    nmea = pd.DataFrame(
        {
            "station_id": ["SX"] * 3,
            "checksum_ok": [True, True, True],
            "sentence_type": ["GPRMC", "GPRMC", "GPRMC"],
            "status": ["A", "A", "A"],
            "logger_ts": pd.to_datetime(["2025-03-01 00:10", "2025-03-01 00:20", "2025-03-01 00:30"]),
            "gps_datetime": pd.to_datetime(["2025-03-01 06:10", "2025-03-01 06:20", "2025-03-01 06:30"]),
        }
    )
    pack = PackData(
        root=tmp_path,
        stations=pd.DataFrame(index=["SX"]),
        raw_weather={"SX": raw},
        nmea=nmea,
        maintenance=pd.DataFrame(),
    )
    weather, flags = correct_clock(pack)
    assert len(flags) == 1
    assert flags[0].action == "correct"
    assert flags[0].start_utc == pd.Timestamp("2025-03-01 00:10")
    assert weather["SX"]["timestamp_utc"].tolist() == list(
        pd.to_datetime(
            [
                "2025-03-01 00:00",
                "2025-03-01 01:00",
                "2025-03-01 06:10",
                "2025-03-01 06:20",
                "2025-03-01 06:30",
            ]
        )
    )
