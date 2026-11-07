# sensor_health.py: a one-pass health report for the sensor log.
# It streams data/sensors.csv row by row and never stores the whole file.
import argparse
import csv
from collections import Counter, defaultdict, deque
from collections.abc import Iterable, Iterator
from itertools import groupby
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

NUMERIC = ("temperature_c", "humidity_pct", "vibration_mm_s")


class Reading(NamedTuple):
    timestamp: str
    sensor_id: str
    temperature_c: float | None
    status: str


def read_rows(path: str) -> Iterator[dict[str, str]]:
    """Source: yield each CSV row as a dict of strings."""
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def count_blanks(
    rows: Iterable[dict[str, str]], blanks: Counter[str]
) -> Iterator[dict[str, str]]:
    """Pass-through: count blank numeric cells per sensor."""
    for row in rows:
        blanks[row["sensor_id"]] += sum(1 for col in NUMERIC if not row[col])
        yield row


def parse(rows: Iterable[dict[str, str]]) -> Iterator[Reading]:
    """Transform: typed readings; a blank temperature becomes None."""
    for row in rows:
        temp = row["temperature_c"]
        value = float(temp) if temp else None
        yield Reading(row["timestamp"], row["sensor_id"], value, row["status"])


class SensorStats:
    """Running statistics of one sensor; updated one reading at a time."""

    def __init__(self, window: int) -> None:
        self.recent: deque[float] = deque(maxlen=window)
        self.readings = 0
        self.status: Counter[str] = Counter()
        self.spikes = 0
        self.day_temps: list[float] = []  # normal readings of the current day
        self.daily_means: list[float] = []

    def add(self, r: Reading, jump: float) -> bool:
        """Update the statistics; return True if the reading is a spike."""
        self.readings += 1
        self.status[r.status] += 1
        if r.temperature_c is None:
            return False
        full = len(self.recent) == self.recent.maxlen
        if full and r.temperature_c - fmean(self.recent) > jump:
            self.spikes += 1
            return True  # keep the spike out of the window and the daily mean
        self.recent.append(r.temperature_c)
        self.day_temps.append(r.temperature_c)
        return False

    def end_day(self) -> None:
        if self.day_temps:
            self.daily_means.append(fmean(self.day_temps))
        self.day_temps = []

    def problem_share(self) -> float:
        """Share of readings with status warn or fail."""
        return (self.status["warn"] + self.status["fail"]) / self.readings

    def drift(self) -> float:
        """Change of the daily mean per day, from the first day to the last."""
        days = len(self.daily_means)
        return (self.daily_means[-1] - self.daily_means[0]) / (days - 1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Stream a sensor health report.")
    parser.add_argument("path", help="sensor CSV file, e.g. data/sensors.csv")
    parser.add_argument("--window", type=int, default=6, help="readings per baseline")
    parser.add_argument("--jump", type=float, default=6.0, help="spike size in °C")
    parser.add_argument("--out", default="output/spikes.csv", help="spike CSV file")
    args = parser.parse_args()

    blanks: Counter[str] = Counter()
    stats: defaultdict[str, SensorStats] = defaultdict(lambda: SensorStats(args.window))
    readings = parse(count_blanks(read_rows(args.path), blanks))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "sensor_id", "temperature_c"])
        # The file is sorted by timestamp: groupby on the date gives one group per day.
        for _day, day_readings in groupby(readings, key=lambda r: r.timestamp[:10]):
            for r in day_readings:
                if stats[r.sensor_id].add(r, args.jump):
                    writer.writerow([r.timestamp, r.sensor_id, r.temperature_c])
            for sensor in stats.values():
                sensor.end_day()

    print(f"Sensor health report: {args.path}")
    print(f"Baseline {args.window} readings, spike jump {args.jump} °C")
    print("sensor  readings  blanks  spikes  warn  fail  problem %  drift °C/day")
    for sensor_id in sorted(stats):
        s = stats[sensor_id]
        print(
            f"{sensor_id:<6}  {s.readings:>8}  {blanks[sensor_id]:>6}  {s.spikes:>6}"
            f"  {s.status['warn']:>4}  {s.status['fail']:>4}"
            f"  {100 * s.problem_share():>9.1f}"
            f"  {s.drift():>+z12.2f}"  # z: show -0.00 as +0.00
        )
    rows = sum(s.readings for s in stats.values())
    spikes = sum(s.spikes for s in stats.values())
    drifting = [k for k in sorted(stats) if abs(stats[k].drift()) > 0.2]
    wearing = [k for k in sorted(stats) if stats[k].problem_share() > 0.05]
    print(f"Rows: {rows}. Spikes written to {out.as_posix()}: {spikes}")
    print("Drifting (> 0.2 °C/day):", ", ".join(drifting) or "none")
    print("Wearing (> 5% warn or fail):", ", ".join(wearing) or "none")


if __name__ == "__main__":
    main()
