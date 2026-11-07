from cleaning import parse_price


def test_parse_price_plain():
    assert parse_price("$79.99") == 79.99


def test_parse_price_thousands_separator():
    assert parse_price("$1,299.00") == 1299.0
