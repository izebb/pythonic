import csv
from datetime import date
from pathlib import Path

import pytest

from cleaning import REGIONS, clean_file


@pytest.fixture(scope="session")
def cleaned(tmp_path_factory):
    out = tmp_path_factory.mktemp("clean") / "sales_clean.csv"
    counts = clean_file(Path("data/sales_raw.csv"), out)
    with out.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return counts, rows


def test_counts_add_up(cleaned):
    counts, rows = cleaned
    dropped = counts["duplicates"] + counts["bad_quantity"]
    assert counts["read"] == dropped + counts["written"]
    assert counts["written"] == len(rows)


def test_known_counts(cleaned):
    counts, _ = cleaned
    assert counts == {
        "read": 1200,
        "duplicates": 36,
        "bad_quantity": 10,
        "written": 1154,
    }


def test_no_duplicate_rows(cleaned):
    _, rows = cleaned
    keys = [tuple(row.values()) for row in rows]
    assert len(keys) == len(set(keys))


def test_dates_inside_the_sales_period(cleaned):
    _, rows = cleaned
    dates = [date.fromisoformat(row["order_date"]) for row in rows]
    assert min(dates) >= date(2023, 1, 1)
    assert max(dates) <= date(2024, 12, 31)


def test_regions_are_clean(cleaned):
    _, rows = cleaned
    assert {row["region"] for row in rows} <= REGIONS | {""}


def test_quantities_and_prices(cleaned):
    _, rows = cleaned
    assert all(1 <= int(row["quantity"]) <= 100 for row in rows)
    prices = [float(row["unit_price"]) for row in rows if row["unit_price"]]
    assert min(prices) > 0
