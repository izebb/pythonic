import sqlite3
from collections.abc import Iterator

import pytest

from c04_queries import revenue_by_region


@pytest.fixture
def empty_db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE sales (order_id TEXT, region TEXT, revenue REAL)")
    yield conn
    conn.close()


@pytest.fixture
def sales_db(empty_db: sqlite3.Connection) -> sqlite3.Connection:
    rows = [
        ("O000004", "West", 224.1),
        ("O000005", "East", 29.99),
        ("O000009", "West", 179.0),
    ]
    empty_db.executemany("INSERT INTO sales VALUES (?, ?, ?)", rows)
    return empty_db


def test_revenue_by_region(sales_db):
    assert revenue_by_region(sales_db) == [("West", 403.1), ("East", 29.99)]


def test_empty_table_gives_no_rows(empty_db):
    assert revenue_by_region(empty_db) == []
