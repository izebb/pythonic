"""Parse the price and discount columns and compute line revenue."""

MISSING_TOKENS = frozenset({"", "N/A", "-"})


def parse_price(text: str) -> float | None:
    """Turn '$1,299.00' into 1299.0. Return None for a missing token."""
    if text.strip() in MISSING_TOKENS:
        return None
    return float(text.strip().removeprefix("$").replace(",", ""))


def parse_discount(text: str) -> float:
    """Turn '0.05' into 0.05. A missing discount means no discount: 0.0."""
    if text.strip() in MISSING_TOKENS:
        return 0.0
    value = float(text)
    if not 0 <= value < 1:
        raise ValueError(f"discount out of range: {text!r}")
    return value


def line_revenue(unit_price: float, quantity: int, discount: float = 0.0) -> float:
    """Revenue of one sales line, rounded to cents."""
    if quantity < 1:
        raise ValueError(f"quantity must be at least 1, got {quantity}")
    return round(unit_price * quantity * (1 - discount), 2)
