# churn_ci.py: bootstrap churn-rate intervals per contract type in a process pool.
import csv
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

RESAMPLES = 2_000


def load_flags(path: str) -> dict[str, list[int]]:
    """Churned flags (0 or 1) grouped by contract, sorted by contract name."""
    flags: dict[str, list[int]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            flags[row["contract"]].append(int(row["churned"]))
    return dict(sorted(flags.items()))


def churn_ci(flags: list[int]) -> tuple[float, float, float]:
    """Churn rate and its 95% bootstrap interval."""
    rng = random.Random(42)  # own seed per task: same result in any process
    n = len(flags)
    rates = sorted(sum(rng.choices(flags, k=n)) / n for _ in range(RESAMPLES))
    low = rates[int(0.025 * RESAMPLES)]
    high = rates[int(0.975 * RESAMPLES) - 1]
    return sum(flags) / n, low, high


def main() -> None:
    groups = load_flags("data/customers.csv")
    with ProcessPoolExecutor(max_workers=3) as pool:
        parallel = list(pool.map(churn_ci, groups.values()))
    for contract, (rate, low, high) in zip(groups, parallel, strict=True):
        print(f"{contract:<15} churn {rate:6.1%}  95% CI {low:6.1%} to {high:6.1%}")
    sequential = [churn_ci(flags) for flags in groups.values()]
    print("Same as sequential:", parallel == sequential)
    assert parallel == sequential


if __name__ == "__main__":
    main()
