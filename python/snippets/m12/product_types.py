"""Types for the saved product pages in data/api/."""

import json
from pathlib import Path
from typing import Literal, TypedDict, cast


class Price(TypedDict):
    amount: float
    currency: Literal["USD"]


class Rating(TypedDict):
    average: float
    count: int


class Product(TypedDict):
    id: str
    name: str
    category: str
    price: Price
    in_stock: bool
    stock: int
    rating: Rating
    launch_date: str
    url: str


class ProductPage(TypedDict):
    page: int
    per_page: int
    total: int
    total_pages: int
    next: str | None
    data: list[Product]


def load_page(path: Path) -> ProductPage:
    with path.open(encoding="utf-8") as f:
        return cast(ProductPage, json.load(f))
