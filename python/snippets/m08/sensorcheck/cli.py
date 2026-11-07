"""Command-line interface of sensorcheck."""

import argparse
from pathlib import Path

from . import __version__
from .checks import summarize
from .loader import NUMBER_COLUMNS, load_readings

SENSORS = ["S1", "S2", "S3", "S4"]


def build_parser():
    """Return the argument parser of the sensorcheck command."""
    parser = argparse.ArgumentParser(
        prog="sensorcheck",
        description="Check sensor readings against a valid range.",
    )
    parser.add_argument("path", type=Path, help="sensor CSV file")
    parser.add_argument(
        "--column",
        choices=NUMBER_COLUMNS,
        default="temperature_c",
        help="column to check (default: %(default)s)",
    )
    parser.add_argument(
        "--sensor",
        choices=SENSORS,
        action="append",
        help="check only this sensor; repeat for several (default: all)",
    )
    parser.add_argument("--low", type=float, default=18.0, help="lowest valid value")
    parser.add_argument("--high", type=float, default=30.0, help="highest valid value")
    parser.add_argument(
        "--fail-on-alert",
        action="store_true",
        help="exit with code 1 if any reading is out of range",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def number(value, width=8):
    """Format a statistic right-aligned; None (no data) becomes n/a."""
    return f"{value:>{width}.2f}" if value is not None else f"{'n/a':>{width}}"


def format_summary(summary, column, low, high):
    """Return the report lines for a summary dict."""
    lines = [
        f"Column {column}, valid range {low} to {high}",
        f"{'sensor':<7}{'readings':>9}{'missing':>8}{'mean':>8}"
        f"{'min':>8}{'max':>8}{'out of range':>14}",
    ]
    for sensor, s in summary.items():
        lines.append(
            f"{sensor:<7}{s['readings']:>9,}{s['missing']:>8}{number(s['mean'])}"
            f"{number(s['min'])}{number(s['max'])}{s['out_of_range']:>14}"
        )
    return lines


def main(argv=None):
    """Run the check and return the exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.low >= args.high:
        parser.error(f"--low ({args.low}) must be below --high ({args.high})")
    if not args.path.is_file():
        parser.error(f"file not found: {args.path}")
    rows = load_readings(args.path, sensors=args.sensor)
    summary = summarize(rows, args.column, args.low, args.high)
    for line in format_summary(summary, args.column, args.low, args.high):
        print(line)
    alerts = sum(s["out_of_range"] for s in summary.values())
    print(f"Alerts: {alerts}")
    return 1 if args.fail_on_alert and alerts else 0
