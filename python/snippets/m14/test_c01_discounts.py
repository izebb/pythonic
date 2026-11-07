import pytest

from cleaning import parse_discount


@pytest.mark.parametrize(
    ("text", "expected"), [("0.0", 0.0), ("0.05", 0.05), (" 0.2 ", 0.2)]
)
def test_valid_discounts(text, expected):
    assert parse_discount(text) == expected


@pytest.mark.parametrize("token", ["", "N/A", "-"])
def test_missing_means_no_discount(token):
    assert parse_discount(token) == 0.0


@pytest.mark.parametrize("text", ["1", "1.5", "-0.1", "15"])
def test_out_of_range(text):
    with pytest.raises(ValueError, match="out of range"):
        parse_discount(text)


def test_text_is_rejected():
    with pytest.raises(ValueError, match="could not convert"):
        parse_discount("ten percent")
