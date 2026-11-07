from draft_cleaning import normalize_regions, parse_price


def test_price_plain():
    assert parse_price("$79.99") == 79.99


def test_price_thousands_separator():
    assert parse_price("$1,299.00") == 1299.0


def test_regions_case_and_spaces():
    raw = ["north", " East "]
    assert normalize_regions(raw) == ["North", "East"]


def test_price_count():
    prices = [parse_price(text) for text in ["$14.99", "$59.99", "$249.00"]]
    assert len(prices) == 3
