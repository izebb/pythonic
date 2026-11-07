"""Summarize the temperature readings in data/readings.txt."""

from pathlib import Path

READINGS_PATH = Path("data") / "readings.txt"
ALERT_C = 22.5  # facility rule: warn above 22.5 °C


def read_values(path: Path) -> tuple[list[float], list[str]]:
    """Return the valid readings and the raw lines that are not numbers."""
    values: list[float] = []
    skipped: list[str] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                values.append(float(line))
            except ValueError:
                skipped.append(line)
    return values, skipped


def summarize(values: list[float]) -> dict[str, float]:
    """Return the count, mean and maximum of the readings."""
    if not values:
        return {}
    return {"count": len(values), "mean": sum(values) / len(values), "max": max(values)}


def main() -> None:
    """Print the summary of data/readings.txt."""
    values, skipped = read_values(READINGS_PATH)
    stats = summarize(values)
    print(f"Valid readings: {stats['count']}")
    print(f"Mean: {stats['mean']:.2f} C")
    print(f"Skipped lines: {len(skipped)}")
    if stats["max"] > ALERT_C:
        print(f"Warning: max above {ALERT_C} C")


if __name__ == "__main__":
    main()
