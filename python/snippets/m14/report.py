"""Summaries of cleaned sales data."""

import os
from pathlib import Path

import pandas as pd


def revenue_by_region(sales: pd.DataFrame) -> pd.DataFrame:
    """Total revenue and number of lines per region, largest revenue first."""
    return (
        sales.groupby("region", as_index=False)
        .agg(revenue=("revenue", "sum"), lines=("revenue", "size"))
        .sort_values("revenue", ascending=False, ignore_index=True)
    )


def print_summary(counts: dict[str, int]) -> None:
    """Print the counts that clean_file returns, one per line."""
    for name, value in counts.items():
        print(f"{name:<13}{value:>6,}")


def data_dir() -> Path:
    """The data folder: $SALES_DATA_DIR if it is set, else ./data."""
    return Path(os.environ.get("SALES_DATA_DIR", "data"))
