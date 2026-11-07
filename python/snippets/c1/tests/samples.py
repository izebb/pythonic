"""Sample sales lines with known totals, shared by the tests."""

HEADER = (
    "order_id",
    "order_date",
    "store_id",
    "region",
    "channel",
    "product",
    "category",
    "quantity",
    "revenue",
)
# Electronics 1,350.50 (2 orders), Clothing 120.00, Books 45.00: total 1,515.50.
LINES = """
O1,2024-01-05,S01,North,store,Laptop,Electronics,1,900.00
O1,2024-01-05,S01,North,store,Novel,Books,2,30.00
O2,2024-02-10,S04,South,online,Tablet,Electronics,1,450.50
O3,2024-04-01,S04,South,store,Sweater,Clothing,3,120.00
O4,2023-12-30,S07,East,online,Novel,Books,1,15.00
"""
ROWS = tuple(tuple(line.split(",")) for line in LINES.split())
