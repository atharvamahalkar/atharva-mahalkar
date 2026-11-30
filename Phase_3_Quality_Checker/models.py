"""Core data structures for the Phase 3 checker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import pandas as pd

ACTIONS = {"exclude", "correct", "keep"}
OUTPUT_COLUMNS = [
    "station_id",
    "channel",
    "start_utc",
    "end_utc",
    "issue",
    "action",
    "note",
]


@dataclass(frozen=True)
class Flag:
    """One validated issue interval.

    ``confidence`` and ``counter_evidence`` are internal Phase 2/3 review
    fields. They are intentionally not written to ``flags.csv``.
    """

    station_id: str
    channel: str
    start_utc: pd.Timestamp
    end_utc: pd.Timestamp
    issue: str
    action: str
    note: str
    confidence: str = "medium"
    counter_evidence: str = ""

    def __post_init__(self) -> None:
        if self.action not in ACTIONS:
            raise ValueError(f"Invalid action: {self.action}")
        if pd.isna(self.start_utc) or pd.isna(self.end_utc):
            raise ValueError("Flag timestamps must not be missing")
        if self.end_utc < self.start_utc:
            raise ValueError("Flag end must not be before start")

    def as_row(self) -> dict[str, str]:
        return {
            "station_id": self.station_id,
            "channel": self.channel,
            "start_utc": self.start_utc.strftime("%Y-%m-%d %H:%M"),
            "end_utc": self.end_utc.strftime("%Y-%m-%d %H:%M"),
            "issue": self.issue,
            "action": self.action,
            "note": self.note,
        }


def format_timestamp(value: pd.Timestamp | datetime | str) -> str:
    return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M")


def sort_flags(flags: list[Flag]) -> list[Flag]:
    return sorted(
        flags,
        key=lambda flag: (
            flag.station_id,
            flag.start_utc,
            flag.channel,
            flag.issue,
        ),
    )
