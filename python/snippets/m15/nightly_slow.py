# nightly_slow.py: the nightly sales report, before any optimization.
import csv
import random
import statistics
import time
from pathlib import Path

NETWORK_DELAY = 0.2  # each file read waits this long for the network drive
RESAMPLES = 10_000  # bootstrap resamples per category


def read_report(path: Path) -> list[dict[str, str]]:
    """Read one monthly report file from the (slow) network drive."""
    time.sleep(NETWORK_DELAY)
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_lines(folder: str) -> list[dict[str, str]]:
    lines: list[dict[str, str]] = []
    for path in sorted(Path(folder).glob("2024-*.csv")):
        lines += read_report(path)
    return lines


def load_stores(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def find_city(stores: list[dict[str, str]], store_id: str) -> str:
    for store in stores:
        if store["store_id"] == store_id:
            return store["city"]
    raise KeyError(store_id)


def bootstrap_ci(values: list[float]) -> tuple[float, float]:
    """95% bootstrap confidence interval of the mean."""
    rng = random.Random(42)
    means = []
    for _ in range(RESAMPLES):
        means.append(statistics.mean(rng.choices(values, k=len(values))))
    means.sort()
    return means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]


def format_report(
    lines: list[dict[str, str]],
    revenue_by_city: dict[str, float],
    by_category: dict[str, list[float]],
    intervals: list[tuple[float, float]],
) -> str:
    total = sum(float(line["revenue"]) for line in lines)
    top = sorted(revenue_by_city.items(), key=lambda item: item[1], reverse=True)[:3]
    out = [
        "Nightly sales report, 2024-01 to 2024-06",
        f"Lines: {len(lines)}   Revenue: {total:,.2f}",
        "Top cities: " + ", ".join(f"{city} {rev:,.2f}" for city, rev in top),
        f"{'Category':<12}{'lines':>6}{'mean':>9}   95% CI of the mean",
    ]
    for (category, values), (low, high) in zip(
        by_category.items(), intervals, strict=True
    ):
        mean = statistics.fmean(values)
        out.append(
            f"{category:<12}{len(values):>6}{mean:>9.2f}   {low:.2f} to {high:.2f}"
        )
    return "\n".join(out)


def build_report(
    folder: str = "data/reports", stores_path: str = "data/stores.csv"
) -> str:
    lines = load_lines(folder)
    stores = load_stores(stores_path)
    revenue_by_city: dict[str, float] = {}
    by_category: dict[str, list[float]] = {}
    for line in lines:
        city = find_city(stores, line["store_id"])
        revenue = float(line["revenue"])
        revenue_by_city[city] = revenue_by_city.get(city, 0.0) + revenue
        by_category.setdefault(line["category"], []).append(revenue)
    by_category = dict(sorted(by_category.items()))
    intervals = [bootstrap_ci(values) for values in by_category.values()]
    return format_report(lines, revenue_by_city, by_category, intervals)


def main() -> None:
    start = time.perf_counter()
    print(build_report())
    print(f"Built in {time.perf_counter() - start:.2f} s")


if __name__ == "__main__":
    main()
