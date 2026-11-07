"""Validate the rows of a raw sales file and count every problem.

Usage: python validate.py data/sales_raw.csv
"""

import argparse
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

MISSING_TOKENS = frozenset({"", "N/A", "-"})
REGIONS = frozenset({"North", "South", "East", "West"})
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%B %d, %Y")
REQUIRED = ("customer_id", "region", "channel", "unit_price", "discount")


def is_missing(text: str) -> bool:
    return text.strip() in MISSING_TOKENS


def is_date(text: str) -> bool:
    """True when text matches one of the three date formats of the file."""
    for fmt in DATE_FORMATS:
        try:
            datetime.strptime(text.strip(), fmt)
        except ValueError:
            continue
        return True
    return False


def region_problem(text: str) -> str | None:
    if text in REGIONS:
        return None
    if text.strip().title() in REGIONS:
        return "region needs cleaning"
    return "unknown region"


def to_price(text: str) -> float | None:
    try:
        return float(text.strip().removeprefix("$").replace(",", ""))
    except ValueError:
        return None


def validate_row(row: dict[str, str]) -> list[str]:
    """Return the problems of one row; an empty list means the row is clean."""
    problems = [f"missing {name}" for name in REQUIRED if is_missing(row[name])]
    if not is_date(row["order_date"]):
        problems.append("bad date")
    if not is_missing(row["region"]) and (issue := region_problem(row["region"])):
        problems.append(issue)
    if row["product"] != " ".join(row["product"].split()):
        problems.append("product needs cleaning")
    quantity = int(row["quantity"])
    if not 1 <= quantity <= 100:
        problems.append("bad quantity")
    price = None if is_missing(row["unit_price"]) else to_price(row["unit_price"])
    if not is_missing(row["unit_price"]) and price is None:
        problems.append("bad price")
    if price is not None and not is_missing(row["discount"]):
        expected = price * quantity * (1 - float(row["discount"]))
        if abs(expected - float(row["revenue"])) > 0.01:
            problems.append("revenue mismatch")
    return problems


def validate_file(path: Path) -> Counter[str]:
    """Count the rows, the exact duplicates and every problem in a raw file."""
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    counts: Counter[str] = Counter(rows=len(rows))
    counts["duplicates"] = len(rows) - len({tuple(row.values()) for row in rows})
    for row in rows:
        counts.update(validate_row(row))
    return counts


def print_report(counts: Counter[str]) -> None:
    """Print rows and duplicates first, then the problems, most common first."""
    print(f"{'rows':<24}{counts['rows']:>6,}")
    print(f"{'duplicates':<24}{counts['duplicates']:>6,}")
    problems = [(n, c) for n, c in counts.items() if n not in ("rows", "duplicates")]
    for name, count in sorted(problems, key=lambda item: (-item[1], item[0])):
        print(f"{name:<24}{count:>6,}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a raw sales CSV file.")
    parser.add_argument("path", type=Path, help="the raw CSV file")
    args = parser.parse_args(argv)
    if not args.path.is_file():
        parser.error(f"file not found: {args.path}")
    print_report(validate_file(args.path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
