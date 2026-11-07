"""Look up product prices by id; a missing id gives None."""

PRICES: dict[str, float] = {"P001": 79.99, "P002": 249.0, "P006": 349.0}


def price_of(product_id: str) -> float | None:
    return PRICES.get(product_id)


for product_id in ("P001", "P999"):
    price = price_of(product_id)
    if price is None:
        print(f"{product_id}: unknown")
    else:
        print(f"{product_id}: {price:.2f}")

assert price_of("P002") == 249.0
assert price_of("P999") is None
