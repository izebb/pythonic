"""Read the sensor CSV file. Blank cells become None."""

import csv
from pathlib import Path

NUMBER_COLUMNS = ["temperature_c", "humidity_pct", "vibration_mm_s"]


def to_float(text):
    """Convert a cell to float; a blank cell is a missing value (None)."""
    text = text.strip()
    return float(text) if text else None


def load_readings(path, sensors=None):
    """Return the rows of a sensor CSV file, optionally for some sensors only."""
    rows = []
    with Path(path).open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if sensors and row["sensor_id"] not in sensors:
                continue
            for column in NUMBER_COLUMNS:
                row[column] = to_float(row[column])
            rows.append(row)
    return rows
