"""Look up product prices by id (with a type bug)."""

PRICES: dict[str, float] = {"P001": 79.99, "P002": 249.0, "P006": 349.0}


def price_of(product_id: str) -> float:
    return PRICES.get(product_id)


print(price_of("P001"), price_of("P999"))
# TODO: make the return hint honest and handle a missing id at the caller
