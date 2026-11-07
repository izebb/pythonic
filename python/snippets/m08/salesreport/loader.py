"""Read a sales CSV file into a list of dictionaries."""

import csv
from pathlib import Path

# Columns that hold numbers, and the function that converts each one.
NUMBER_COLUMNS = {
    "unit_price": float,
    "quantity": int,
    "discount": float,
    "revenue": float,
}


def load_sales(path, year=None):
    """Return the rows of a sales CSV file, with the numbers converted.

    With a year, keep only the order lines of that year.
    """
    rows = []
    with Path(path).open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if year is not None and not row["order_date"].startswith(str(year)):
                continue
            for column, convert in NUMBER_COLUMNS.items():
                row[column] = convert(row[column])
            rows.append(row)
    return rows
