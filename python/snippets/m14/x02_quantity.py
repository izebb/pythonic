"""Parse the quantity column of the raw sales file."""


def parse_quantity(text: str, low: int = 1, high: int = 100) -> int:
    """Turn ' 3 ' into 3. Reject text that is not a whole number in [low, high]."""
    try:
        quantity = int(text)
    except ValueError:
        raise ValueError(f"not a whole number: {text!r}") from None
    if not low <= quantity <= high:
        raise ValueError(f"quantity out of range: {quantity}")
    return quantity
