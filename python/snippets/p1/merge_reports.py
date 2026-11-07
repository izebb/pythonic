"""merge_reports.py: total units and revenue of the monthly extracts."""

import csv
from pathlib import Path

COLUMNS = [
    "order_id", "order_date", "store_id", "product", "category", "quantity", "revenue"
]


def read_rows(path):
    """Return the rows of one extract as dicts."""
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)  # skip the header
        return [dict(zip(COLUMNS, row, strict=True)) for row in reader]


def to_numbers(row):
    """Convert the numeric fields of one row."""
    return int(row["quantity"]), float(row["revenue"])


def month_totals(path):
    """Return (units, revenue) of one extract."""
    units = revenue = 0
    for row in read_rows(path):
        quantity, amount = to_numbers(row)
        units += quantity
        revenue += amount
    return units, revenue


def main():
    for path in sorted(Path("data/reports").glob("*.csv")):
        units, revenue = month_totals(path)
        print(f"{path.name}: {units} units, {revenue:,.2f}")


if __name__ == "__main__":
    main()
