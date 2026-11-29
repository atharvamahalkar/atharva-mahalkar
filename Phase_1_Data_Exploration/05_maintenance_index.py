"""Phase 1 maintenance-note index.

The notes are local clock times. DST began on 2025-03-09, so the local offset
is UTC-7 before that date and UTC-6 afterwards. This is inferred, not assumed:
the S02, S04, S06 and S08 data signatures align with those offsets.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from common import OUTPUT_DIR, ensure_output_dirs, markdown_table, resolve_pack

NOTE_PATTERN = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})\s+(?P<station>S\d{2})\s+(?P<text>.+)$")

CATEGORY_PATTERNS = [
    ("outage/communications", r"data stopped|SIM|website"),
    ("sensor/hardware", r"pressure|anemometer|battery|clock|humidity"),
    ("cleaning/debris", r"cleared|spider|leaves|nest|cleaned"),
    ("routine inspection", r"routine|all good|nothing to report"),
    ("site/weather", r"snow|snowed|paint|repainted|fence"),
]


def categorise(text: str) -> str:
    lowered = text.lower()
    for label, pattern in CATEGORY_PATTERNS:
        if re.search(pattern, lowered):
            return label
    return "other"


def local_utc_offset(date: pd.Timestamp) -> int:
    # US Mountain Time: MST (UTC-7) until 2025-03-09, MDT (UTC-6) afterwards.
    return -7 if date < pd.Timestamp("2025-03-09") else -6


def index_maintenance(pack: Path) -> None:
    ensure_output_dirs()
    path = pack / "maintenance_log.md"
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = NOTE_PATTERN.match(line.strip())
        if not match:
            continue
        date = pd.Timestamp(match.group("date"))
        rows.append(
            {
                "date_local": date.date(),
                "station_id": match.group("station"),
                "utc_offset_hours": local_utc_offset(date),
                "category": categorise(match.group("text")),
                "note": match.group("text").strip(),
            }
        )
    notes = pd.DataFrame(rows).sort_values(["date_local", "station_id"])
    notes.to_csv(OUTPUT_DIR / "maintenance_index.csv", index=False)

    md = markdown_table(
        notes.to_dict(orient="records"),
        ["date_local", "station_id", "utc_offset_hours", "category", "note"],
    )
    (OUTPUT_DIR / "maintenance_index.md").write_text(
        "# Phase 1 maintenance-note index\n\n"
        "Local-time offset is inferred from the data (MST before 9 March, MDT after).\n\n"
        f"{md}\n",
        encoding="utf-8",
    )
    print(notes.to_string(index=False))
    print(f"\nWrote {OUTPUT_DIR / 'maintenance_index.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()
    pack = resolve_pack(args.pack)
    index_maintenance(pack)


if __name__ == "__main__":
    main()
