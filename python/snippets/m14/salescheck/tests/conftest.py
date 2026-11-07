import csv
from collections.abc import Callable
from pathlib import Path

import pytest


@pytest.fixture
def clean_row() -> dict[str, str]:
    """A real line of data/sales_raw.csv that has no problems."""
    return {
        "order_id": "O000004",
        "order_date": "2023-01-01",
        "customer_id": "C01087",
        "store_id": "S11",
        "region": "West",
        "channel": "store",
        "product_id": "P002",
        "product": "Noise-Cancelling Headphones",
        "category": "Electronics",
        "unit_price": "$249.00",
        "quantity": "1",
        "discount": "0.1",
        "revenue": "224.1",
    }


@pytest.fixture
def make_row(clean_row: dict[str, str]) -> Callable[..., dict[str, str]]:
    """Return a function that builds a row: the clean row plus some changes."""

    def _make_row(**changes: str) -> dict[str, str]:
        return clean_row | changes

    return _make_row


@pytest.fixture
def write_csv(tmp_path: Path) -> Callable[[list[dict[str, str]]], Path]:
    """Return a function that writes rows to a CSV file in tmp_path."""

    def _write_csv(rows: list[dict[str, str]]) -> Path:
        path = tmp_path / "raw.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        return path

    return _write_csv
