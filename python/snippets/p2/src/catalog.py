"""Scrape the price table and the links of the shop's catalog page."""

import csv
import os
from pathlib import Path
from typing import TypedDict
from urllib.parse import urljoin

from bs4 import BeautifulSoup

BASE_URL = "https://shop.example.com"


class Row(TypedDict):
    id: str
    name: str
    price: float
    in_stock: bool


def parse_price(text: str) -> float:
    """Turn a price such as '$1,299.00' into 1299.0."""
    cleaned = text.strip().removeprefix("$").replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"not a price: {text!r}") from None


def parse_catalog(html: str) -> list[Row]:
    """Return one Row per line of the table#products."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[Row] = []
    for tr in soup.select("table#products tbody tr"):
        cells = [td.get_text(strip=True) for td in tr.select("td")]
        rows.append(
            {
                "id": str(tr["data-id"]),
                "name": cells[1],
                "price": parse_price(cells[3]),
                "in_stock": cells[4] == "In stock",
            }
        )
    return rows


def product_links(html: str) -> dict[str, str]:
    """Map each product card's id to the absolute URL of its page."""
    soup = BeautifulSoup(html, "html.parser")
    links: dict[str, str] = {}
    for card in soup.select("article.product-card[data-product-id]"):
        for link in card.select("h2.product-name a[href]"):
            links[str(card["data-product-id"])] = urljoin(BASE_URL, str(link["href"]))
    return links


def next_page(html: str) -> str | None:
    """Return the absolute URL of the rel="next" link, or None on the last page."""
    link = BeautifulSoup(html, "html.parser").select_one('a[rel="next"]')
    return None if link is None else urljoin(BASE_URL, str(link["href"]))


def write_csv(rows: list[Row], path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(Row.__annotations__))
        writer.writeheader()
        writer.writerows(rows)


def report(rows: list[Row]) -> None:
    """Print the products that cost more than PRICE_ALERT (default 500)."""
    limit = float(os.environ.get("PRICE_ALERT", "500"))
    expensive = [row["id"] for row in rows if row["price"] > limit]
    print(f"{len(expensive)} of {len(rows)} products above {limit:.0f}: {expensive}")


if __name__ == "__main__":  # smoke check: python src/catalog.py
    page = Path("data/api/catalog.html").read_text(encoding="utf-8")
    rows = parse_catalog(page)
    assert len(rows) == 12
    assert next_page(page) is not None
    report(rows)
