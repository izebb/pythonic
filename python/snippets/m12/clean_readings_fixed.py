"""Clean data/readings.txt and summarize the temperatures."""

from pathlib import Path
from statistics import mean


def parse_reading(text: str) -> float | None:
    """Return the reading in °C, or None for a broken line."""
    try:
        return float(text)
    except ValueError:
        return None


def summarize(values: list[float]) -> dict[str, float]:
    """Return the count, mean, minimum and maximum of the readings."""
    return {
        "count": len(values),
        "mean": round(mean(values), 2),
        "min": min(values),
        "max": max(values),
    }


lines = Path("data/readings.txt").read_text(encoding="utf-8").splitlines()
parsed = [parse_reading(line) for line in lines]
values = [value for value in parsed if value is not None]
print(summarize(values))
