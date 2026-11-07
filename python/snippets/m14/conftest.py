"""Fixtures shared by every test file in this folder."""

from pathlib import Path

import pytest

# Six rows modeled on real lines of data/sales_raw.csv: one of each problem.
RAW_SAMPLE = """\
order_id,order_date,region,product,unit_price,quantity,discount
O000133,2023-01-10, North ,Wireless Earbuds,$79.99,1,0.0
O000145,2023-01-11,West,55-inch 4K Smart TV,"$1,299.00",2,0.0
O001806,2023-05-11,,Wireless Earbuds,$79.99,1,-
O002118,27/05/2023,South,Mineral Sunscreen SPF 50,$15.99,999,0.05
O002353,"June 9, 2023",North,Electric Toothbrush ,$59.99,2,0.0
O002353,"June 9, 2023",North,Electric Toothbrush ,$59.99,2,0.0
"""


@pytest.fixture
def raw_row() -> dict[str, str]:
    """One messy row, as csv.DictReader returns it."""
    return {
        "order_id": "O000096",
        "order_date": "January 7, 2023",
        "region": " North ",
        "product": "Chef's  Knife Set ",
        "unit_price": "$129.95",
        "quantity": "1",
        "discount": "N/A",
    }


@pytest.fixture
def raw_csv(tmp_path: Path) -> Path:
    """Write RAW_SAMPLE to a fresh temporary folder and return its path."""
    path = tmp_path / "sales_raw.csv"
    path.write_text(RAW_SAMPLE, encoding="utf-8")
    return path
