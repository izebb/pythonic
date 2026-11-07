"""sensor_queries.py: fast answers to maintenance questions about sensor logs.

Each query uses the structure that fits it: bisect for time ranges, a heap for
the top k, a monotonic deque for a rolling maximum and one pass for streaks.
"""

import csv
import heapq
import math
import random
from bisect import bisect_left
from collections import defaultdict, deque

# (timestamp, temperature_c, vibration_mm_s, status); blank cells become None
Reading = tuple[str, float | None, float | None, str]
FAIL_VIBRATION = 11.2  # mm/s, the fail rule of the dataset
WINDOW = 6  # readings: one hour at one reading per 10 minutes


def to_float(text: str) -> float | None:
    return float(text) if text else None


def load_series(path: str) -> dict[str, list[Reading]]:
    """Return the readings of each sensor, sorted by timestamp."""
    series: dict[str, list[Reading]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            series[row["sensor_id"]].append(
                (
                    row["timestamp"],
                    to_float(row["temperature_c"]),
                    to_float(row["vibration_mm_s"]),
                    row["status"],
                )
            )
    for readings in series.values():
        readings.sort(key=lambda r: r[0])  # one run if the file is sorted: O(n)
    return dict(series)


def lower_bound(times: list[str], target: str, counter: list[int]) -> int:
    """First index with times[i] >= target; counter[0] counts comparisons."""
    lo, hi = 0, len(times)
    while lo < hi:
        mid = (lo + hi) // 2
        counter[0] += 1
        if times[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def between(readings: list[Reading], start: str, end: str) -> list[Reading]:
    """Readings with start <= timestamp < end, found with two binary searches."""
    i = bisect_left(readings, start, key=lambda r: r[0])
    j = bisect_left(readings, end, key=lambda r: r[0])
    return readings[i:j]


def count_linear(times: list[str], start: str, end: str, counter: list[int]) -> int:
    """The same count with a full scan; counter[0] counts comparisons."""
    total = 0
    for t in times:
        counter[0] += 1
        if start <= t < end:
            total += 1
    return total


def top_vibration(readings: list[Reading], k: int) -> list[Reading]:
    """The k readings with the highest vibration, highest first."""
    valid = (r for r in readings if r[2] is not None)
    return heapq.nlargest(k, valid, key=lambda r: r[2])


def rolling_max(values: list[float], k: int) -> list[float]:
    """Maximum of every window of k values, with a monotonic deque: O(n)."""
    window: deque[int] = deque()
    maxima: list[float] = []
    for i, value in enumerate(values):
        while window and values[window[-1]] <= value:
            window.pop()
        window.append(i)
        if window[0] <= i - k:
            window.popleft()
        if i >= k - 1:
            maxima.append(values[window[0]])
    return maxima


def longest_run(readings: list[Reading], status: str) -> tuple[int, str, str]:
    """Longest run of consecutive readings with this status: (length, first, last)."""
    best = (0, "", "")
    run_start = None
    for i, r in enumerate(readings):
        if r[3] != status:
            run_start = None
            continue
        if run_start is None:
            run_start = i
        length = i - run_start + 1
        if length > best[0]:
            best = (length, readings[run_start][0], r[0])
    return best


def main() -> None:
    """Load the log, run every query and print the report."""
    series = load_series("data/sensors.csv")
    print("Sensor log report")
    print("=================")
    for sensor_id, readings in sorted(series.items()):
        length, first, last = longest_run(readings, "ok")
        print(
            f"{sensor_id}: {len(readings)} readings, longest ok run {length}"
            f" ({first[:16]} to {last[:16]})"
        )

    s4 = series["S4"]
    print("\nTop 3 vibration readings of S4:")
    for ts, _, vibration, status in top_vibration(s4, 3):
        print(f"  {ts}  {vibration:5.2f} mm/s  {status}")

    valid = [(r[0], r[2]) for r in s4 if r[2] is not None]
    maxima = rolling_max([v for _, v in valid], WINDOW)
    first_fail = next(i for i, m in enumerate(maxima) if m >= FAIL_VIBRATION)
    fail_windows = sum(1 for m in maxima if m >= FAIL_VIBRATION)
    print(f"\nRolling 1-hour max of S4 vibration: {len(maxima)} windows")
    print(f"  at fail level (>= {FAIL_VIBRATION} mm/s): {fail_windows}")
    print(f"  first one ends at {valid[first_fail + WINDOW - 1][0]}")

    night = between(s4, "2024-05-13T00:00:00", "2024-05-13T06:00:00")
    vib = [r[2] for r in night if r[2] is not None]
    print(f"\nS4 on 2024-05-13 00:00-06:00: {len(night)} readings, mean vibration"
          f" {sum(vib) / len(vib):.2f} mm/s")

    times = [r[0] for r in s4]
    rng = random.Random(42)
    queries = []
    for _ in range(500):
        a, b = sorted(rng.sample(times, 2))
        queries.append((a, b))
    linear, binary = [0], [0]
    for a, b in queries:
        fast = lower_bound(times, b, binary) - lower_bound(times, a, binary)
        assert fast == count_linear(times, a, b, linear)
    bound = 2 * math.ceil(math.log2(len(times) + 1))
    print(f"\n500 range queries: linear {linear[0]:,} comparisons, binary {binary[0]:,}"
          f" (at most {bound} per query)")


if __name__ == "__main__":
    main()
