"""discounts.py: price helpers for promotions."""

RATES = [0.0, 0.05, 0.1, 0.2]  # the discount levels used in data/sales.csv


def apply_discount(price, rate):
    """Return the price after a discount rate, rounded to cents."""
    if not 0 <= rate < 1:
        raise ValueError(f"rate must be in [0, 1), got {rate}")
    return round(price * (1 - rate), 2)


def main():
    """Print the price of the Noise-Cancelling Headphones at every rate."""
    for rate in RATES:
        print(f"{rate:>4.0%} off: {apply_discount(249.00, rate):7.2f} USD")


if __name__ == "__main__":
    main()
