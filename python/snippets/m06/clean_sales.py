# clean_sales.py: total the revenue of three raw lines from data/sales_raw.csv.
# The prices are text, as in the file: "$249.00", "$1,299.00" and "N/A".

rows = [
    {"order_id": "O000004", "unit_price": "$249.00", "quantity": "1"},
    {"order_id": "O000145", "unit_price": "$1,299.00", "quantity": "2"},
    {"order_id": "O002982", "unit_price": "N/A", "quantity": "2"},
]


def parse_price(text):
    """Turn price text such as "$1,299.00" into the float 1299.0."""
    return float(text.removeprefix("$").replace(",", ""))


def line_revenue(row):
    price = parse_price(row["unit_price"])
    return price * int(row["quantity"])


def total_revenue(rows):
    total = 0.0
    for row in rows:
        total += line_revenue(row)
    return total


print("Total revenue:", total_revenue(rows))
