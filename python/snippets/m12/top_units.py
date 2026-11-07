"""Find the three largest order quantities in data/sales.csv."""


def top_three(values: list[int]) -> list[int]:
    """Return the three largest values, largest first."""
    return sorted(values, reverse=True)[:3]


with open("data/sales.csv", encoding="utf-8") as f:
    next(f)  # skip the header row
    quantities = [line.split(",")[10] for line in f]  # column 10 is quantity

print(top_three(quantities))
