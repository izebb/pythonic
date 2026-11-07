import pytest

from cleaning import parse_discount, parse_price


def test_plain_price():
    assert parse_price("$79.99") == 79.99


def test_thousands_separator():
    assert parse_price("$1,299.00") == 1299.0


def test_surrounding_spaces():
    assert parse_price(" $14.99 ") == 14.99


def test_missing_tokens_give_none():
    assert parse_price("") is None
    assert parse_price("N/A") is None
    assert parse_price("-") is None


def test_garbage_is_rejected():
    with pytest.raises(ValueError, match="could not convert"):
        parse_price("$12.x0")


def test_missing_discount_means_no_discount():
    assert parse_discount("N/A") == 0.0


def test_discount_must_be_a_fraction():
    with pytest.raises(ValueError, match="out of range"):
        parse_discount("15")
