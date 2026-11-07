"""validate_sales.py: check a raw sales file before the cleaning step.

Usage: python validate_sales.py [path]   (default: data/sales_raw.csv)

Exit code 0: the file was checked; bad rows are counted and logged.
Exit code 1: the file cannot be used (missing file or missing columns).
"""

import csv
import logging
import sys
from pathlib import Path

log = logging.getLogger("validate")

LOG_FILE = Path("output/validation.log")
MISSING_TOKENS = {"", "N/A", "-"}  # cleaning.na_values in data/config.json
REQUIRED_COLUMNS = [
    "order_id",
    "customer_id",
    "region",
    "channel",
    "unit_price",
    "quantity",
    "discount",
]
MIN_QUANTITY, MAX_QUANTITY = 1, 50  # thresholds in data/config.json
MAX_DISCOUNT = 0.2


# --- Exceptions ---------------------------------------------------------
class DataValidationError(Exception):
    """A value in the input data breaks a rule."""

    def __init__(self, message, *, column=None, line_number=None):
        super().__init__(message)
        self.column = column
        self.line_number = line_number


class MissingColumnError(DataValidationError):
    """A required column is not in the header."""


class MissingValueError(DataValidationError):
    """A required cell is empty or holds a missing-value token."""


class InvalidValueError(DataValidationError):
    """A cell has a value, but the value breaks a rule."""


# --- Logging ------------------------------------------------------------
def setup_logging():
    """Summary lines to the terminal; every detail, with a time, to a file."""
    LOG_FILE.parent.mkdir(exist_ok=True)
    log.setLevel(logging.DEBUG)
    console = logging.StreamHandler()  # stderr
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    to_file = logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_file.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-8s %(name)s %(message)s")
    )
    log.addHandler(console)
    log.addHandler(to_file)


# --- Checks -------------------------------------------------------------
def check_columns(header, source):
    missing = [name for name in REQUIRED_COLUMNS if name not in (header or [])]
    if missing:
        raise MissingColumnError(
            f"{Path(source).name}: missing columns {missing}", column=missing[0]
        )


def require(row, column, line_number):
    """Return the stripped cell text, or raise MissingValueError."""
    text = row[column].strip()
    if text in MISSING_TOKENS:
        raise MissingValueError(
            f"line {line_number}: {column} is missing ({row[column]!r})",
            column=column,
            line_number=line_number,
        )
    return text


def parse_number(row, column, line_number, convert):
    """Convert a required cell with int or float; raise on bad text."""
    text = require(row, column, line_number)
    try:
        return convert(text.removeprefix("$").replace(",", ""))
    except ValueError as err:
        raise InvalidValueError(
            f"line {line_number}: {column} {text!r} is not a number",
            column=column,
            line_number=line_number,
        ) from err


def check_range(value, low, high, column, line_number):
    if not low <= value <= high:
        raise InvalidValueError(
            f"line {line_number}: {column} {value} is outside {low}-{high}",
            column=column,
            line_number=line_number,
        )
    return value


def row_problems(row, line_number):
    """Return a list with one DataValidationError per broken rule."""
    problems = []
    for column in ("customer_id", "region", "channel"):
        try:
            require(row, column, line_number)
        except DataValidationError as err:
            problems.append(err)
    try:
        price = parse_number(row, "unit_price", line_number, float)
        check_range(price, 0.01, float("inf"), "unit_price", line_number)
    except DataValidationError as err:
        problems.append(err)
    try:
        quantity = parse_number(row, "quantity", line_number, int)
        check_range(quantity, MIN_QUANTITY, MAX_QUANTITY, "quantity", line_number)
    except DataValidationError as err:
        problems.append(err)
    try:
        discount = parse_number(row, "discount", line_number, float)
        check_range(discount, 0.0, MAX_DISCOUNT, "discount", line_number)
    except DataValidationError as err:
        problems.append(err)
    return problems


# --- Main ---------------------------------------------------------------
def validate(path):
    """Validate one file. Return (rows, bad_rows, problems by column)."""
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        check_columns(reader.fieldnames, path)
        rows = bad_rows = 0
        by_column = {}
        for line_number, row in enumerate(reader, start=2):
            rows += 1
            problems = row_problems(row, line_number)
            if problems:
                bad_rows += 1
            for err in problems:
                log.debug("%s: %s", type(err).__name__, err)
                key = f"{type(err).__name__} {err.column}"
                by_column[key] = by_column.get(key, 0) + 1
    assert bad_rows <= rows, "counted more bad rows than rows"
    return rows, bad_rows, by_column


def main(argv):
    setup_logging()
    path = argv[1] if len(argv) > 1 else "data/sales_raw.csv"
    log.info("validating %s", path)
    try:
        rows, bad_rows, by_column = validate(path)
    except FileNotFoundError as err:
        log.critical("cannot read %s: %s", path, err.strerror)
        return 1
    except MissingColumnError as err:
        log.critical("%s", err)
        return 1
    except Exception:
        log.exception("unexpected error while validating %s", path)
        raise
    log.info("%d rows read, %d valid, %d rejected", rows, rows - bad_rows, bad_rows)
    for key in sorted(by_column):
        log.warning("%-30s %3d", key, by_column[key])
    log.info("details: %s", LOG_FILE)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
