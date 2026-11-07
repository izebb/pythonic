"""Revenue per category from data/sales.csv, with full hints."""

import csv
from collections.abc import Iterable


def revenue_by_category(rows: Iterable[dict[str, str]]) -> dict[str, float]:
    totals: dict[str, float] = {}
    for row in rows:
        category = row["category"]
        totals[category] = totals.get(category, 0.0) + float(row["revenue"])
    return totals


def top_categories(totals: dict[str, float], n: int = 3) -> list[str]:
    return sorted(totals, key=lambda category: totals[category], reverse=True)[:n]


with open("data/sales.csv", encoding="utf-8", newline="") as f:
    totals = revenue_by_category(csv.DictReader(f))
for category in top_categories(totals):
    print(f"{category:<12} {totals[category]:>14,.2f}")

assert top_categories({"A": 1.0, "B": 3.0, "C": 2.0}, n=2) == ["B", "C"]
assert round(sum(totals.values()), 2) == 3596523.83
