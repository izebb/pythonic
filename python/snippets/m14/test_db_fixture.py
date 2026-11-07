import sqlite3
from collections.abc import Iterator

import pytest


@pytest.fixture
def sales_db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE sales (region TEXT, revenue REAL)")
    conn.executemany(
        "INSERT INTO sales VALUES (?, ?)",
        [("North", 224.1), ("North", 79.99), ("West", 2598.0)],
    )
    yield conn  # the test runs here
    conn.close()  # teardown: runs after the test, even if it failed


def test_row_count(sales_db):
    (count,) = sales_db.execute("SELECT COUNT(*) FROM sales").fetchone()
    assert count == 3


def test_north_revenue(sales_db):
    query = "SELECT SUM(revenue) FROM sales WHERE region = 'North'"
    (total,) = sales_db.execute(query).fetchone()
    assert total == pytest.approx(304.09)
