"""Which hint should a read-only price function accept?"""


def mean_price(prices: list[float]) -> float:
    return sum(prices) / len(prices)


whole_dollar_prices = [79, 249, 15]  # mypy infers list[int]
print(mean_price(whole_dollar_prices))
print(mean_price((79.99, 249.0)))
# TODO: choose a better parameter hint and justify it
