from c13_shipping import shipping_cost


def test_small_order_pays_standard_rate():
    assert shipping_cost(59.99, "East") == 4.99


def test_large_order_ships_free():
    assert shipping_cost(249.0, "North") == 0.0
