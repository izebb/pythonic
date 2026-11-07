# nightly_fast.py: the same report, profiled, fixed and run concurrently.
import cProfile
import csv
import pstats
import random
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import nightly_slow as slow


def bootstrap_ci(values: list[float]) -> tuple[float, float]:
    """Same seed and draws as the slow version; sum() / n instead of statistics.mean."""
    rng = random.Random(42)
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(slow.RESAMPLES))
    return means[int(0.025 * slow.RESAMPLES)], means[int(0.975 * slow.RESAMPLES) - 1]


def build_report(
    folder: str = "data/reports", stores_path: str = "data/stores.csv"
) -> str:
    paths = sorted(Path(folder).glob("2024-*.csv"))
    with ThreadPoolExecutor(max_workers=len(paths)) as pool:  # I/O-bound: threads
        files = list(pool.map(slow.read_report, paths))  # keeps the month order
    lines = [line for file in files for line in file]

    with open(stores_path, newline="", encoding="utf-8") as f:
        city_of = {row["store_id"]: row["city"] for row in csv.DictReader(f)}
    revenue_by_city: dict[str, float] = {}
    by_category: dict[str, list[float]] = {}
    for line in lines:
        city = city_of[line["store_id"]]  # O(1) instead of a scan
        revenue = float(line["revenue"])
        revenue_by_city[city] = revenue_by_city.get(city, 0.0) + revenue
        by_category.setdefault(line["category"], []).append(revenue)
    by_category = dict(sorted(by_category.items()))

    with ProcessPoolExecutor(max_workers=len(by_category)) as pool:  # CPU-bound
        intervals = list(pool.map(bootstrap_ci, by_category.values()))
    return slow.format_report(lines, revenue_by_city, by_category, intervals)


def profile_slow() -> None:
    """Call counts of the slow version: they show where the time goes."""
    with cProfile.Profile() as profiler:
        slow.build_report()
    funcs = pstats.Stats(profiler).get_stats_profile().func_profiles
    names = ["read_report", "<built-in method time.sleep>", "find_city",
             "bootstrap_ci", "mean"]  # fmt: skip
    print("Slow version, call counts:")
    for name in names:
        print(f"  {name:<30}{funcs[name].ncalls:>8}")


def main() -> None:
    profile_slow()
    start = time.perf_counter()
    before = slow.build_report()
    slow_s = time.perf_counter() - start
    start = time.perf_counter()
    after = build_report()
    fast_s = time.perf_counter() - start

    print(after)
    print("Same report:", after == before)
    print("Speed-up at least 3x:", slow_s / fast_s >= 3)
    assert after == before


if __name__ == "__main__":
    main()
