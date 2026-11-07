from collections import Counter


def test_lines_per_region(orders):
    counts = Counter(order["region"] for order in orders)
    assert counts == {"West": 3, "East": 1}


def test_order_ids_are_unique(orders):
    ids = [order["order_id"] for order in orders]
    assert len(ids) == len(set(ids))
