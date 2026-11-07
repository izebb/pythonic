from datetime import date

import pytest

from cleaning import normalize_region, parse_date, parse_price


@pytest.mark.parametrize(("text", "expected"), [("$79.99", 79.99), ("N/A", None)])
def test_price(text, expected):
    assert parse_price(text) == expected


@pytest.mark.parametrize("raw", ["north", " East "])
def test_region(raw):
    assert normalize_region(raw) in {"North", "East"}


@pytest.mark.parametrize(("text", "expected"), [("2023-01-07", date(2023, 1, 7))])
def test_date(text, expected):
    assert parse_date(text) == expected
