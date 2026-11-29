"""Run every Phase 1 exploration script in order.

Usage:
    python Phase_1_Data_Exploration/run_all.py --pack .
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = [
    "01_inventory.py",
    "02_weather_profile.py",
    "03_gps_profile.py",
    "04_ghi_investigation.py",
    "05_maintenance_index.py",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=".", help="Path to the data pack")
    args = parser.parse_args()

    for script in SCRIPTS:
        print("\n" + "=" * 78)
        print(f"Running {script}")
        print("=" * 78)
        subprocess.run(
            [sys.executable, str(HERE / script), "--pack", args.pack],
            check=True,
            cwd=HERE.parent,
        )

    print("\nPhase 1 exploration complete.")


if __name__ == "__main__":
    main()
