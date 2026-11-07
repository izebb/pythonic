"""revenue_tools.py: helpers for the revenue of order lines."""


def line_revenue(unit_price, quantity, discount=0.0):
    """Return the revenue of one order line, rounded to cents."""
    return round(unit_price * quantity * (1 - discount), 2)


def main():
    """A quick self-test with line 1 of data/sales.csv."""
    print("Self-test:", line_revenue(69.99, 1, 0.05))


if __name__ == "__main__":
    main()
