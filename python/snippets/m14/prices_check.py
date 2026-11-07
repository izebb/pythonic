from cleaning import parse_price


def check_plain_price():
    assert parse_price("$79.99") == 79.99


def check_missing_price():
    assert parse_price("N/A") is None
