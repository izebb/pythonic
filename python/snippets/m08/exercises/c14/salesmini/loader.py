"""loader.py: read the revenue column; depends only on settings."""

import csv

from .settings import REVENUE_COLUMN


def load_revenues(path):
    """Return the revenue column of a sales CSV file as floats."""
    with open(path, newline="", encoding="utf-8") as file:
        return [float(row[REVENUE_COLUMN]) for row in csv.DictReader(file)]
