# bootstrap_parallel.py: bootstrap confidence intervals per category, three ways.
import csv
import random
import statistics
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

RESAMPLES = 2_000


def load_revenue(path: str) -> dict[str, list[float]]:
    """Group the revenue of each sales line by product category."""
    by_category: dict[str, list[float]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by_category[row["category"]].append(float(row["revenue"]))
    return dict(sorted(by_category.items()))


def bootstrap_ci(values: list[float]) -> tuple[float, float]:
    """95% bootstrap confidence interval of the mean. Pure Python, CPU-bound."""
    rng = random.Random(42)  # the same seed in every process: same result
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(RESAMPLES))
    return means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]


def main() -> None:
    data = load_revenue("data/sales.csv")
    groups = list(data.values())

    start = time.perf_counter()
    sequential = [bootstrap_ci(values) for values in groups]
    t_seq = time.perf_counter() - start

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=6) as pool:
        threaded = list(pool.map(bootstrap_ci, groups))
    t_thr = time.perf_counter() - start

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=6) as pool:
        parallel = list(pool.map(bootstrap_ci, groups))
    t_proc = time.perf_counter() - start

    for (category, values), (low, high) in zip(data.items(), parallel, strict=True):
        mean = statistics.fmean(values)
        print(f"{category:<12} mean {mean:7.2f}  95% CI {low:7.2f} to {high:7.2f}")
    print("Same results:", sequential == threaded == parallel)
    print("Threads no faster than sequential:", t_thr > 0.7 * t_seq)
    print("Processes faster than threads:", t_proc < 0.8 * t_thr)
    print(f"Sequential: {t_seq:.2f} s")
    print(f"Threads:    {t_thr:.2f} s")
    print(f"Processes:  {t_proc:.2f} s")


if __name__ == "__main__":
    main()
