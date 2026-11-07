"""SQL queries on a sales table."""

import sqlite3


def revenue_by_region(conn: sqlite3.Connection) -> list[tuple[str, float]]:
    """Total revenue per region, largest first."""
    query = """
        SELECT region, ROUND(SUM(revenue), 2) AS revenue
        FROM sales
        GROUP BY region
        ORDER BY revenue DESC
    """
    return conn.execute(query).fetchall()
