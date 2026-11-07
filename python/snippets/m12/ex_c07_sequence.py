"""A read-only price function accepts any sequence of numbers."""

from collections.abc import Sequence


def mean_price(prices: Sequence[float]) -> float:
    return sum(prices) / len(prices)


whole_dollar_prices = [79, 249, 15]
print(round(mean_price(whole_dollar_prices), 2))
print(round(mean_price((79.99, 249.0)), 2))

assert mean_price([1, 2, 3]) == 2.0
assert round(mean_price((79.99, 249.0)), 3) == 164.495
