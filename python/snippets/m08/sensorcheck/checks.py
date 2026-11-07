"""Summarize one numeric column per sensor and count out-of-range readings."""


def summarize(rows, column, low, high):
    """Return {sensor_id: stats dict} for one column, sorted by sensor id."""
    groups = {}
    for row in rows:
        groups.setdefault(row["sensor_id"], []).append(row[column])
    summary = {}
    for sensor in sorted(groups):
        values = groups[sensor]
        present = [v for v in values if v is not None]
        summary[sensor] = {
            "readings": len(values),
            "missing": len(values) - len(present),
            "mean": sum(present) / len(present),
            "min": min(present),
            "max": max(present),
            "out_of_range": sum(1 for v in present if not low <= v <= high),
        }
    return summary
