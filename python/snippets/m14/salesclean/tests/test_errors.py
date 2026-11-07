import pytest

from salesclean.prices import line_revenue, parse_discount, parse_price


@pytest.mark.parametrize("token", ["", "N/A", "-"])
def test_missing_tokens(token):
    assert parse_price(token) is None
    assert parse_discount(token) == 0.0


@pytest.mark.parametrize("text", ["1.5", "-0.1"])
def test_discount_out_of_range(text):
    with pytest.raises(ValueError, match="out of range"):
        parse_discount(text)


def test_zero_quantity_is_rejected():
    with pytest.raises(ValueError, match="at least 1"):
        line_revenue(79.99, 0)
