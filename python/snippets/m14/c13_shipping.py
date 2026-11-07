"""Shipping cost of an online order, in USD."""


def shipping_cost(order_total: float, region: str, express: bool = False) -> float:
    """Free from 100 USD; the West pays a surcharge; express doubles it plus 5."""
    if order_total < 0:
        raise ValueError("order_total must not be negative")
    if order_total >= 100:
        cost = 0.0
    else:
        cost = 4.99
        if region == "West":
            cost += 2.0
    if express:
        cost = cost * 2 + 5
    return round(cost, 2)
