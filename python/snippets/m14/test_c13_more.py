import pytest

from c13_shipping import shipping_cost


def test_negative_total_is_rejected():
    with pytest.raises(ValueError, match="negative"):
        shipping_cost(-1.0, "East")


def test_west_pays_a_surcharge():
    assert shipping_cost(59.99, "West") == 6.99


def test_express_doubles_and_adds_five():
    assert shipping_cost(59.99, "East", express=True) == 14.98


def test_express_on_a_free_order_costs_five():
    assert shipping_cost(249.0, "North", express=True) == 5.0
