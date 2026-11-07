"""Revenue per category from data/sales.csv (no hints yet)."""

import csv


def revenue_by_category(rows):
    totals = {}
    for row in rows:
        category = row["category"]
        totals[category] = totals.get(category, 0.0) + float(row["revenue"])
    return totals


def top_categories(totals, n=3):
    return sorted(totals, key=totals.get, reverse=True)[:n]


with open("data/sales.csv", encoding="utf-8", newline="") as f:
    totals = revenue_by_category(csv.DictReader(f))
for category in top_categories(totals):
    print(f"{category:<12} {totals[category]:>14,.2f}")
# TODO: add hints until mypy --strict passes, without changing the output
