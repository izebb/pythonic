"""Command-line tool: clean a raw sales file and print a summary."""

import argparse
from pathlib import Path

from cleaning import clean_file
from report import print_summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean a raw sales CSV file.")
    parser.add_argument("src", type=Path, help="the raw CSV file")
    parser.add_argument("dst", type=Path, help="where to write the clean CSV file")
    args = parser.parse_args(argv)
    if not args.src.is_file():
        parser.error(f"file not found: {args.src}")
    print_summary(clean_file(args.src, args.dst))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
