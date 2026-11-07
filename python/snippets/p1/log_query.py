"""log_query.py: filter and count the lines of an application log."""

import argparse
import re
import textwrap
from collections import Counter
from datetime import datetime, time

LINE = re.compile(
    r"^(?P<stamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d{3} "
    r"(?P<level>\w+) \[(?P<component>\w+)\] (?P<message>.*)$"
)
LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40}


def clock_time(text):
    """Parse HH:MM for argparse, with a clear message for bad input."""
    try:
        return datetime.strptime(text, "%H:%M").time()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"invalid time {text!r}, use HH:MM such as 09:30"
        ) from None


def positive_int(text):
    """Parse a count of 1 or more for argparse."""
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise argparse.ArgumentTypeError(f"invalid count {text!r}, use 1 or more")
    return value


def parse_line(line):
    """Return the fields of a normal log line, or None for other lines."""
    match = LINE.match(line)
    if match is None:
        return None
    record = match.groupdict()
    record["stamp"] = datetime.strptime(record["stamp"], "%Y-%m-%d %H:%M:%S")
    return record


def build_parser():
    """Return the argument parser of the command."""
    parser = argparse.ArgumentParser(description="Filter and count log lines.")
    parser.add_argument("logfile", help="path of the log file")
    parser.add_argument(
        "--level", choices=LEVELS, default="INFO", help="minimum level (INFO)"
    )
    parser.add_argument("--component", help="keep only this component")
    parser.add_argument(
        "--between",
        nargs=2,
        type=clock_time,
        metavar=("START", "END"),
        help="keep lines from START to END (HH:MM)",
    )
    parser.add_argument(
        "--show", type=positive_int, metavar="N", help="print the first N lines"
    )
    return parser


def main(argv=None):
    """Run the command; return the number of kept lines."""
    parser = build_parser()
    args = parser.parse_args(argv)
    start, end = args.between or (time.min, time.max)
    if start > end:
        parser.error("--between: START must not be after END")

    total = 0
    kept = []
    with open(args.logfile, encoding="utf-8") as file:
        for line in file:
            record = parse_line(line)
            if record is None:
                continue
            total += 1
            if LEVELS[record["level"]] < LEVELS[args.level]:
                continue
            if args.component and record["component"] != args.component:
                continue
            if start <= record["stamp"].time() <= end:
                kept.append(record)

    print(f"Matched {len(kept)} of {total} log lines")
    for component, count in Counter(r["component"] for r in kept).most_common():
        print(f"  {component:<10} {count:>4}")
    for record in kept[: args.show or 0]:
        message = textwrap.shorten(record["message"], width=60, placeholder=" ...")
        print(
            f"{record['stamp']:%H:%M:%S} {record['level']:<7} "
            f"[{record['component']}] {message}"
        )
    return len(kept)


if __name__ == "__main__":
    main()
