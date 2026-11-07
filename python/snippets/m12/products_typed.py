"""The product summary with types: mypy now sees the bug."""

from pathlib import Path

from product_types import ProductPage, load_page


def in_stock_names(page: ProductPage) -> list[str]:
    return [item["name"] for item in page["data"] if item["in_stock"]]


def average_price(page: ProductPage) -> float:
    prices = [item["price"] for item in page["data"]]
    return round(sum(prices) / len(prices), 2)


page = load_page(Path("data/api/products_page_1.json"))
print(len(in_stock_names(page)), "products in stock")
print("Average price:", average_price(page))
