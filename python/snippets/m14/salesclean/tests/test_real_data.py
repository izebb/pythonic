import csv
from pathlib import Path

import pytest

from salesclean.prices import parse_discount, parse_price

# The course folder holds both salesclean/ and data/.
RAW = Path(__file__).resolve().parents[2] / "data" / "sales_raw.csv"


@pytest.mark.slow
def test_every_price_and_discount_parses():
    with RAW.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    prices = [parse_price(row["unit_price"]) for row in rows]
    discounts = [parse_discount(row["discount"]) for row in rows]
    assert len(rows) == 1200
    assert sum(price is None for price in prices) == 10
    assert all(price > 0 for price in prices if price is not None)
    assert all(0 <= discount < 1 for discount in discounts)
