import pytest

from salesclean.prices import line_revenue, parse_discount, parse_price


@pytest.mark.parametrize(
    ("text", "expected"), [("$79.99", 79.99), ("$1,299.00", 1299.0)]
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


def test_parse_discount():
    assert parse_discount("0.05") == 0.05


def test_line_revenue():
    assert line_revenue(249.0, 3, 0.1) == pytest.approx(672.3)
