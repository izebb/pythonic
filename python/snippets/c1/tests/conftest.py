"""Shared fixtures: small sales files with known totals, in a temporary folder."""

import csv
import logging
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import pytest

from salesreport.loader import load_sales
from salesreport.models import SalesData
from samples import HEADER, ROWS


@pytest.fixture
def write_csv(tmp_path: Path) -> Callable[..., Path]:
    """Return a function that writes a CSV file into tmp_path."""

    def write(
        name: str = "sales.csv",
        rows: Sequence[Sequence[str]] = ROWS,
        header: Sequence[str] = HEADER,
    ) -> Path:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(rows)
        return path

    return write


@pytest.fixture
def sales_csv(write_csv: Callable[..., Path]) -> Path:
    return write_csv()


@pytest.fixture
def sales_data(sales_csv: Path) -> SalesData:
    return load_sales([sales_csv])


@pytest.fixture(autouse=True)
def reset_package_logger() -> Iterator[None]:
    """Undo the logging setup of main() after each test, so caplog sees records."""
    yield
    logger = logging.getLogger("salesreport")
    logger.handlers.clear()
    logger.setLevel(logging.NOTSET)
    logger.propagate = True
