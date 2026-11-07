"""Revenue of one sales line. This version has a bug."""


def line_revenue(unit_price: float, quantity: int, discount: float = 0.0) -> float:
    return round(unit_price * quantity * (1 - discount / 100), 2)
