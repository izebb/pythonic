"""Normalize the region column of data/sales_raw.csv."""

REGIONS = frozenset({"North", "South", "East", "West"})


def normalize_region(text: str) -> str:
    """Turn 'north' or 'NORTH' into 'North'."""
    region = text.title()
    if region not in REGIONS:
        raise ValueError(f"unknown region: {text!r}")
    return region
