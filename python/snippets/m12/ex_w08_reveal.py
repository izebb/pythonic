"""Predict what mypy reveals for each expression."""

from typing import reveal_type

prices = {"P001": 79.99, "P002": 249.0}
ids = sorted(prices)

reveal_type(prices)
reveal_type(ids)
reveal_type(prices.get("P003"))
reveal_type(len(ids) / 2)
reveal_type([price > 100 for price in prices.values()])
