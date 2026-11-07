# revenue_check.py: recompute the revenue of four lines of data/sales.csv.
# Every line should match the revenue stored in the file. It has a bug.
lines = [
    {
        "order_id": "O000004",
        "product_id": "P002",
        "unit_price": 249.00,
        "quantity": 1,
        "discount": 0.1,
        "revenue": 224.1,
    },
    {
        "order_id": "O000005",
        "product_id": "P022",
        "unit_price": 29.99,
        "quantity": 1,
        "discount": 0.0,
        "revenue": 29.99,
    },
    {
        "order_id": "O000009",
        "product_id": "P012",
        "unit_price": 89.50,
        "quantity": 2,
        "discount": 0.0,
        "revenue": 179.0,
    },
    {
        "order_id": "O000051",
        "product_id": "P001",
        "unit_price": 79.99,
        "quantity": 1,
        "discount": 0.05,
        "revenue": 75.99,
    },
]


def line_revenue(line):
    gross = line["unit_price"] * line["quantity"]
    return round(gross * 1 - line["discount"], 2)


for line in lines:
    expected = line["revenue"]
    if line["order_id"] == "O000004":
        breakpoint()  # inspect the first line with a discount
    got = line_revenue(line)
    status = "ok" if got == expected else "MISMATCH"
    print(f"{line['order_id']}: file {expected}, computed {got} {status}")
