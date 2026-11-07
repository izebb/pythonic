"""Read sales CSV files by column name and validate every row."""

import csv
import logging
from collections.abc import Iterable
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .errors import DataError, InputError, SchemaError
from .models import Sale, SalesData

log = logging.getLogger(__name__)

REQUIRED = frozenset(
    {"order_id", "order_date", "category", "product", "quantity", "revenue"}
)
OPTIONAL = ("region", "channel", "store_id")


def find_csv_files(paths: Iterable[Path]) -> list[Path]:
    """Return the files to read: a folder gives its CSV files, sorted by name.

    A file that is reached twice (by a folder and by its own name) is read once.
    """
    files: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if path.is_dir():
            found = sorted(path.glob("*.csv"))
            if not found:
                raise InputError(f"no CSV files in folder: {path}")
        elif path.is_file():
            found = [path]
        else:
            raise InputError(f"file not found: {path}")
        for file in found:
            if file.resolve() in seen:
                log.warning("%s is given twice; reading it once", file)
                continue
            seen.add(file.resolve())
            files.append(file)
    return files


def text(row: dict[str, str | None], column: str) -> str:
    """Return a stripped, non-empty value. Raise ValueError when it is empty."""
    value = (row.get(column) or "").strip()
    if not value:
        raise ValueError(f"{column} is empty")
    return value


def parse_row(row: dict[str, str | None]) -> Sale:
    """Convert one CSV row to a Sale. Raise ValueError for a bad value."""
    quantity = int(text(row, "quantity"))
    if quantity < 1:
        raise ValueError(f"quantity must be at least 1, got {quantity}")
    raw_revenue = text(row, "revenue")
    try:
        revenue = Decimal(raw_revenue)
    except InvalidOperation:
        raise ValueError(f"revenue is not a number: {raw_revenue!r}") from None
    if not revenue.is_finite() or revenue < 0:
        raise ValueError(f"revenue must not be negative, got {raw_revenue!r}")
    raw_date = text(row, "order_date")
    try:
        order_date = date.fromisoformat(raw_date)
    except ValueError:
        raise ValueError(f"order_date is not YYYY-MM-DD: {raw_date!r}") from None
    optional = {name: (row.get(name) or "").strip() or None for name in OPTIONAL}
    return Sale(
        order_id=text(row, "order_id"),
        order_date=order_date,
        category=text(row, "category"),
        product=text(row, "product"),
        quantity=quantity,
        revenue=revenue,
        **optional,
    )


def read_file(path: Path) -> tuple[list[Sale], frozenset[str], int]:
    """Return the valid sales, the column names and the number of bad rows."""
    sales: list[Sale] = []
    bad = 0
    try:
        # utf-8-sig also reads files that start with a byte-order mark (Excel).
        with path.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None:
                raise DataError(f"{path}: file is empty")
            columns = frozenset(reader.fieldnames)
            missing = REQUIRED - columns
            if missing:
                names = ", ".join(sorted(missing))
                raise SchemaError(f"{path}: missing columns: {names}")
            for row in reader:
                try:
                    sales.append(parse_row(row))
                except ValueError as exc:
                    bad += 1
                    log.debug("%s:%d: %s", path, reader.line_num, exc)
    except UnicodeDecodeError:
        raise InputError(f"{path}: not UTF-8 text") from None
    log.info("read %s: %d valid rows, %d skipped", path, len(sales), bad)
    return sales, columns, bad


def load_sales(paths: Iterable[Path], *, max_bad: float = 0.05) -> SalesData:
    """Load and validate every file. Fail when more than max_bad rows are bad."""
    files = find_csv_files(paths)
    sales: list[Sale] = []
    common: frozenset[str] | None = None
    bad = 0
    for path in files:
        file_sales, columns, file_bad = read_file(path)
        sales.extend(file_sales)
        bad += file_bad
        common = columns if common is None else common & columns
    total = len(sales) + bad
    if total == 0:
        raise DataError("the input has no data rows")
    if bad / total > max_bad:
        raise DataError(
            f"{bad:,} of {total:,} rows ({bad / total:.1%}) are invalid, "
            f"above the {max_bad:.1%} limit; -vv lists them"
        )
    if not sales:  # possible with --max-bad 1
        raise DataError(
            f"the input has no valid rows ({total:,} invalid); -vv lists them"
        )
    if bad:
        log.warning("skipped %d invalid rows of %d", bad, total)
    return SalesData(tuple(sales), common or frozenset(), tuple(files), bad)
