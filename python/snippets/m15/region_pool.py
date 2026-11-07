# region_pool.py: total revenue per region, one task per region.
import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor


def region_total(values: list[float]) -> float:
    """A top-level function: workers can import it by name."""
    return round(sum(values), 2)


def main() -> None:
    revenue_by_region: dict[str, list[float]] = defaultdict(list)
    with open("data/sales.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            revenue_by_region[row["region"]].append(float(row["revenue"]))

    with ProcessPoolExecutor(max_workers=4) as pool:
        totals = list(pool.map(region_total, revenue_by_region.values()))
    ranked = sorted(zip(revenue_by_region, totals, strict=True), key=lambda x: -x[1])
    for region, total in ranked:
        print(f"{region:<6} {total:>12,.2f}")
    assert [region for region, _ in ranked] == ["East", "South", "North", "West"]


if __name__ == "__main__":  # workers import this file; only the parent runs main()
    main()
