"""Tests for src/catalog.py. Run from the project folder: pytest -q"""

import csv
from pathlib import Path

import pytest

from catalog import Row, next_page, parse_price, product_links, report, write_csv


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("$79.99", 79.99),
        ("$1,299.00", 1299.0),
        (" $14.99 ", 14.99),
        ("249", 249.0),
    ],
    ids=["plain", "thousands", "spaces", "no-symbol"],
)
def test_parse_price(text: str, expected: float) -> None:
    assert parse_price(text) == pytest.approx(expected)


@pytest.mark.parametrize("text", ["", "N/A", "$12.50.1"])
def test_parse_price_rejects_bad_text(text: str) -> None:
    with pytest.raises(ValueError, match="not a price"):
        parse_price(text)


def test_table_has_twelve_unique_products(rows: list[Row]) -> None:
    ids = [row["id"] for row in rows]
    assert len(set(ids)) == len(ids) == 12
    assert ids[0] == "P001" and ids[-1] == "P012"


def test_entities_and_stock(rows: list[Row]) -> None:
    by_id = {row["id"]: row for row in rows}
    assert by_id["P008"]["name"] == "Chef's Knife Set"
    assert by_id["P003"]["price"] == 1299.0
    assert [row["id"] for row in rows if not row["in_stock"]] == ["P006"]


def test_links_are_absolute(html: str) -> None:
    links = product_links(html)
    assert len(links) == 12
    assert links["P008"] == "https://shop.example.com/products/p008-chef-s-knife-set"


def test_next_page(html: str) -> None:
    assert next_page(html) == "https://shop.example.com/catalog?page=2"
    assert next_page("<p>last page</p>") is None


def test_write_csv_round_trip(rows: list[Row], tmp_path: Path) -> None:
    path = tmp_path / "prices.csv"
    write_csv(rows, path)
    with open(path, encoding="utf-8", newline="") as file:
        back = list(csv.DictReader(file))
    assert len(back) == 12
    assert back[2] == {
        "id": "P003",
        "name": "55-inch 4K Smart TV",
        "price": "1299.0",
        "in_stock": "True",
    }


def test_report_uses_the_env_limit(
    rows: list[Row],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report(rows)
    monkeypatch.setenv("PRICE_ALERT", "200")
    report(rows)
    assert capsys.readouterr().out.splitlines() == [
        "2 of 12 products above 500: ['P003', 'P004']",
        "5 of 12 products above 200: ['P002', 'P003', 'P004', 'P006', 'P007']",
    ]
