"""The command line: parse the arguments, run one command, return an exit code."""

import argparse
import logging
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from . import __version__
from .config import GroupBy, Period, ReportConfig
from .errors import ExitCode, SalesReportError
from .loader import load_sales
from .report import build_report, summarize
from .writers import WRITERS, get_writer, writer_names

log = logging.getLogger(__name__)
LOG_FORMAT = "%(levelname)s %(name)s: %(message)s"
VERBOSE_HELP = "show progress (-v) or every skipped row (-vv)"


def positive_int(value: str) -> int:
    """argparse type for --top: an int of at least 1."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a whole number: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {number}")
    return number


def fraction(value: str) -> float:
    """argparse type for --max-bad: a number from 0 to 1."""
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {value!r}") from None
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError(f"must be from 0 to 1, got {number}")
    return number


def configure_logging(verbosity: int) -> None:
    """Send this package's log records to stderr: -v for INFO, -vv for DEBUG."""
    levels = {0: logging.WARNING, 1: logging.INFO}
    logger = logging.getLogger("salesreport")
    logger.setLevel(levels.get(verbosity, logging.DEBUG))
    logger.handlers.clear()  # main() may run many times in one test session
    logger.propagate = False  # a host program's root handler must not print twice
    handler = logging.StreamHandler()  # the current sys.stderr
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(handler)


def run_summary(args: argparse.Namespace) -> int:
    summary = summarize(load_sales(args.paths, max_bad=args.max_bad))
    facts = {
        "files": f"{summary.files:,}",
        "sales lines": f"{summary.lines:,}",
        "skipped lines": f"{summary.skipped:,}",
        "orders": f"{summary.orders:,}",
        "units": f"{summary.units:,}",
        "revenue": f"{summary.revenue:,.2f}",
        "first date": f"{summary.first_date}",
        "last date": f"{summary.last_date}",
    }
    for name, value in facts.items():
        print(f"{name:<14}{value:>14}")
    return ExitCode.OK


def run_report(args: argparse.Namespace) -> int:
    config = ReportConfig(
        group_by=GroupBy(args.by),
        period=Period(args.period),
        top=args.top,
        year=args.year,
    )
    report = build_report(load_sales(args.paths, max_bad=args.max_bad), config)
    writer = get_writer(args.format)
    if args.output is None:
        print(writer.render(report), end="")
    else:
        writer.write(report, args.output, overwrite=args.force)
        print(f"wrote {len(report)} rows to {args.output}")
    return ExitCode.OK


def run_formats(args: argparse.Namespace) -> int:
    for name in writer_names():
        writer = WRITERS[name]
        print(f"{name:<10}{writer.suffix:<7}{writer.description}")
    return ExitCode.OK


def build_parser() -> argparse.ArgumentParser:
    """Return the parser of the salesreport command and its subcommands."""
    parser = argparse.ArgumentParser(
        prog="salesreport",
        description="Turn sales CSV files into ranked revenue reports.",
        epilog="Run 'salesreport COMMAND --help' for the options of a command.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument("-v", "--verbose", action="count", default=0, help=VERBOSE_HELP)
    # Options that every data command shares, added through parents=[inputs].
    inputs = argparse.ArgumentParser(add_help=False)
    inputs.add_argument(
        "paths", nargs="+", type=Path, metavar="PATH", help="CSV file or folder"
    )
    inputs.add_argument(
        "--max-bad",
        type=fraction,
        default=0.05,
        metavar="FRACTION",
        help="fail when a larger share of rows is invalid (default: %(default)s)",
    )
    # SUPPRESS: without -v after the command, keep the value of -v before it.
    inputs.add_argument(
        "-v", "--verbose", action="count", default=argparse.SUPPRESS, help=VERBOSE_HELP
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    summary = commands.add_parser(
        "summary", parents=[inputs], help="print headline numbers of the input"
    )
    summary.set_defaults(handler=run_summary)

    report = commands.add_parser(
        "report", parents=[inputs], help="rank revenue by a column and period"
    )
    report.add_argument(
        "--by",
        choices=[g.value for g in GroupBy],
        default=GroupBy.CATEGORY.value,
        help="column to group by (default: %(default)s)",
    )
    report.add_argument(
        "--period",
        choices=[p.value for p in Period],
        default=Period.ALL.value,
        help="time bucket (default: %(default)s)",
    )
    report.add_argument(
        "--top", type=positive_int, metavar="N", help="keep the N best groups"
    )
    report.add_argument("--year", type=int, help="keep only the sales of this year")
    report.add_argument(
        "--format",
        choices=writer_names(),
        default="markdown",
        help="output format (default: %(default)s)",
    )
    report.add_argument(
        "-o", "--output", type=Path, metavar="FILE", help="write to FILE, not stdout"
    )
    report.add_argument("--force", action="store_true", help="replace FILE")
    report.set_defaults(handler=run_report)

    formats = commands.add_parser("formats", help="list the output formats")
    formats.set_defaults(handler=run_formats)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command. argv=None reads the real command line."""
    parser = build_parser()
    args = parser.parse_args(argv)  # exits with 2 on a usage error
    configure_logging(args.verbose)
    handler: Callable[[argparse.Namespace], int] = args.handler
    try:
        code = handler(args)
        sys.stdout.flush()  # a closed pipe fails here, inside the try
    except SalesReportError as exc:
        print(f"{parser.prog}: error: {exc}", file=sys.stderr)
        return exc.exit_code
    except BrokenPipeError:
        # The reader (for example "head") closed stdout. Point stdout at devnull,
        # so the final flush when Python exits does not fail a second time.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return ExitCode.PIPE_CLOSED
    return code
