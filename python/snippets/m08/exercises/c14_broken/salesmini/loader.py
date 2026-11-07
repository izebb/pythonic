"""loader.py (broken): reads the file, but imports a constant from stats."""

import csv

from .stats import REVENUE_COLUMN


def load_revenues(path):
    """Return the revenue column of a sales CSV file as floats."""
    with open(path, newline="", encoding="utf-8") as file:
        return [float(row[REVENUE_COLUMN]) for row in csv.DictReader(file)]
