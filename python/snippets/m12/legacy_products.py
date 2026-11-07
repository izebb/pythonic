"""An old, untyped script that summarizes one saved API page."""

import json


def load_page(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def in_stock_names(page):
    return [item["name"] for item in page["data"] if item["in_stock"]]


def average_price(page):
    prices = [item["price"] for item in page["data"]]
    return round(sum(prices) / len(prices), 2)


page = load_page("data/api/products_page_1.json")
print(len(in_stock_names(page)), "products in stock")
print("Average price:", average_price(page))
