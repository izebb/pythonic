"""Clean the messy columns of data/sales_raw.csv.

Each parse_* function takes the raw text of one cell and returns a clean value.
"""

import csv
from datetime import date, datetime
from pathlib import Path

MISSING_TOKENS = frozenset({"", "N/A", "-"})
REGIONS = frozenset({"North", "South", "East", "West"})
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%B %d, %Y")
MAX_QUANTITY = 100
CLEAN_COLUMNS = [
    "order_id",
    "order_date",
    "region",
    "product",
    "unit_price",
    "quantity",
    "discount",
]


def is_missing(text: str) -> bool:
    """Return True for the tokens that mean "no value" in the raw file."""
    return text.strip() in MISSING_TOKENS


def parse_price(text: str) -> float | None:
    """Turn '$1,299.00' into 1299.0. Return None for a missing token."""
    if is_missing(text):
        return None
    return float(text.strip().removeprefix("$").replace(",", ""))


def parse_discount(text: str) -> float:
    """Turn '0.05' into 0.05. A missing discount means no discount: 0.0."""
    if is_missing(text):
        return 0.0
    value = float(text)
    if not 0 <= value < 1:
        raise ValueError(f"discount out of range: {text!r}")
    return value


def normalize_region(text: str) -> str | None:
    """Turn ' north ' into 'North'. Return None for a missing token."""
    if is_missing(text):
        return None
    region = text.strip().title()
    if region not in REGIONS:
        raise ValueError(f"unknown region: {text!r}")
    return region


def clean_product(name: str) -> str:
    """Remove leading, trailing and repeated inner spaces."""
    return " ".join(name.split())


def parse_date(text: str) -> date:
    """Parse the three date formats of the raw file."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unknown date format: {text!r}")


def is_valid_quantity(quantity: int) -> bool:
    """A sales line sells 1 to MAX_QUANTITY units."""
    return 1 <= quantity <= MAX_QUANTITY


def line_revenue(unit_price: float, quantity: int, discount: float = 0.0) -> float:
    """Revenue of one sales line, rounded to cents."""
    return round(unit_price * quantity * (1 - discount), 2)


def clean_row(row: dict[str, str]) -> dict[str, object]:
    """Clean one raw row, as csv.DictReader returns it."""
    return {
        "order_id": row["order_id"],
        "order_date": parse_date(row["order_date"]),
        "region": normalize_region(row["region"]),
        "product": clean_product(row["product"]),
        "unit_price": parse_price(row["unit_price"]),
        "quantity": int(row["quantity"]),
        "discount": parse_discount(row["discount"]),
    }


def clean_file(src: Path, dst: Path) -> dict[str, int]:
    """Clean a raw sales file, drop duplicates and bad quantities, write dst."""
    with src.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    counts = {"read": len(rows), "duplicates": 0, "bad_quantity": 0, "written": 0}
    seen: set[tuple[str, ...]] = set()
    kept = []
    for row in rows:
        key = tuple(row.values())
        if key in seen:
            counts["duplicates"] += 1
            continue
        seen.add(key)
        if not is_valid_quantity(int(row["quantity"])):
            counts["bad_quantity"] += 1
            continue
        kept.append(clean_row(row))
    with dst.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CLEAN_COLUMNS)
        writer.writeheader()
        writer.writerows(kept)
    counts["written"] = len(kept)
    return counts
