import pytest


def test_total_revenue(orders):
    assert sum(order["revenue"] for order in orders) == pytest.approx(454.59)


def test_west_revenue(orders):
    west = [order["revenue"] for order in orders if order["region"] == "West"]
    assert sum(west) == pytest.approx(424.6)
