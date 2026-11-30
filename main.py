"""Command-line entry point for the reusable data-quality checker."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from .checks import analyze, write_flags
    from .loaders import PackError, load_pack
except ImportError:  # running as a script: python Phase_3_Quality_Checker/main.py ...
    from checks import analyze, write_flags
    from loaders import PackError, load_pack


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Assess a weather-station data pack and write flags.csv.",
    )
    parser.add_argument(
        "pack",
        nargs="?",
        help="Path to the data-pack folder (the folder containing stations.csv and data/).",
    )
    parser.add_argument(
        "--pack",
        dest="pack_option",
        help="Alternative form of the data-pack folder argument.",
    )
    parser.add_argument(
        "--output",
        help="Output CSV path; defaults to flags.csv in the current working directory.",
    )
    return parser


def run(pack_path: str | Path, output: str | Path | None = None) -> tuple[Path, int]:
    pack = load_pack(pack_path)
    flags = analyze(pack)
    destination = Path(output) if output else Path.cwd() / "flags.csv"
    write_flags(flags, destination)
    return destination, len(flags)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.pack and args.pack_option:
        parser.error("Provide the data-pack folder either positionally or with --pack, not both.")
    pack_path = args.pack or args.pack_option
    if not pack_path:
        parser.error("A data-pack folder is required, for example: main.py /path/to/pack")
    try:
        destination, count = run(pack_path, args.output)
        print(f"Wrote {count} flags to {destination}")
        print("Actions: exclude=do not use, correct=defensible correction, keep=unusual but retained.")
        return 0
    except PackError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
