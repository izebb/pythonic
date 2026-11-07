from cleaning import parse_price


def test_plain_price():
    assert parse_price("$79.99") == 79.99


def test_missing_price():
    assert parse_price("N/A") is None
