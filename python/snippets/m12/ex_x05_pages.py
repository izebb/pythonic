"""Stream every product from the saved API pages by following `next`."""

from collections.abc import Iterator
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from product_types import Product, load_page


def page_file(url: str) -> Path:
    """Map an API URL to its saved fixture: ?page=2 -> products_page_2.json."""
    page = parse_qs(urlparse(url).query)["page"][0]
    return Path(f"data/api/products_page_{page}.json")


def iter_products(first: Path) -> Iterator[Product]:
    """Yield the products of every page, one page file at a time."""
    path: Path | None = first
    while path is not None:
        page = load_page(path)
        yield from page["data"]
        next_url = page["next"]
        path = None if next_url is None else page_file(next_url)


def mean_rating_by_category(products: list[Product]) -> dict[str, float]:
    ratings: dict[str, list[float]] = {}
    for product in products:
        ratings.setdefault(product["category"], []).append(product["rating"]["average"])
    return {cat: round(sum(r) / len(r), 2) for cat, r in sorted(ratings.items())}


products = list(iter_products(Path("data/api/products_page_1.json")))
print(len(products), "products")
print("Out of stock:", [p["id"] for p in products if not p["in_stock"]])
for category, rating in mean_rating_by_category(products).items():
    print(f"{category:<12} {rating:.2f}")

assert len({p["id"] for p in products}) == 30
assert page_file("https://api.example.com/v1/products?page=3&per_page=10").name == (
    "products_page_3.json"
)
