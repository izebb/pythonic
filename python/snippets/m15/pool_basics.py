# pool_basics.py: one task per sensor in a pool of worker processes.
import csv
import multiprocessing
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor


def load_temperatures(path: str) -> dict[str, list[float]]:
    """Temperatures per sensor, in time order, without blank readings."""
    by_sensor: dict[str, list[float]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["temperature_c"]:
                by_sensor[row["sensor_id"]].append(float(row["temperature_c"]))
    return dict(sorted(by_sensor.items()))


def max_hourly_mean(temperatures: list[float]) -> float:
    """Highest mean of 6 consecutive valid readings (about one hour)."""
    window = 6
    best = max(
        sum(temperatures[i : i + window]) / window
        for i in range(len(temperatures) - window + 1)
    )
    return round(best, 2)


def main() -> None:
    data = load_temperatures("data/sensors.csv")
    spawn = multiprocessing.get_context("spawn")  # the same start method everywhere
    with ProcessPoolExecutor(max_workers=4, mp_context=spawn) as pool:
        results = list(pool.map(max_hourly_mean, data.values()))  # input order
    for sensor, value in zip(data, results, strict=True):
        print(f"{sensor}: highest hourly mean {value} °C")

    with spawn.Pool(processes=4) as pool:  # the older multiprocessing API
        old_api = pool.map(max_hourly_mean, data.values())
    print("multiprocessing.Pool agrees:", old_api == results)


if __name__ == "__main__":
    main()
