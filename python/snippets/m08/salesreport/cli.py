"""The command-line interface: read the arguments, build the report, print it."""

import argparse
from pathlib import Path

from . import __version__
from .loader import load_sales
from .stats import revenue_by, top_n, total_revenue

GROUP_COLUMNS = ["category", "region", "channel"]


def positive_int(text):
    """Convert text to an int of at least 1. argparse calls it for --top."""
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {value}")
    return value


def build_parser():
    """Return the argument parser of the salesreport command."""
    parser = argparse.ArgumentParser(
        prog="salesreport",
        description="Summarize the revenue in a sales CSV file.",
        epilog="Example: python -m salesreport data/sales.csv --by region --top 3",
    )
    parser.add_argument("path", type=Path, help="CSV file with one row per order line")
    parser.add_argument(
        "--by",
        choices=GROUP_COLUMNS,
        default="category",
        help="column to group by (default: %(default)s)",
    )
    parser.add_argument(
        "--top",
        type=positive_int,
        default=5,
        metavar="N",
        help="show the N largest groups (default: %(default)s)",
    )
    parser.add_argument("--year", type=int, help="keep only the orders of this year")
    parser.add_argument(
        "--share", action="store_true", help="add each group's share of the total"
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def format_report(rows, by, top, share=False):
    """Return the report as a list of text lines."""
    total = total_revenue(rows)
    ranked = top_n(revenue_by(rows, by), top)
    lines = [
        f"Sales report: {len(rows):,} order lines, revenue {total:,.2f} USD",
        f"Top {len(ranked)} by {by}:",
    ]
    for rank, (group, revenue) in enumerate(ranked.items(), start=1):
        line = f"{rank:>2}. {group:<12} {revenue:>14,.2f}"
        if share:
            line += f" {revenue / total:>7.1%}"
        lines.append(line)
    return lines


def main(argv=None):
    """Run the command. argv=None means: read the real command line."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.path.is_file():
        parser.error(f"file not found: {args.path}")
    rows = load_sales(args.path, year=args.year)
    if not rows:
        year_text = f" for year {args.year}" if args.year is not None else ""
        parser.error(f"no order lines{year_text}")
    for line in format_report(rows, args.by, args.top, args.share):
        print(line)
    return 0
