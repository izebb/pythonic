import pytest

from cleaning import clean_row


@pytest.fixture
def tv_row():
    return {
        "order_id": "O000145",
        "order_date": "2023-01-11",
        "region": "West",
        "product": "55-inch 4K Smart TV",
        "unit_price": "$1,299.00",
        "quantity": "2",
        "discount": "0.0",
    }


def test_tv_price(tv_row):
    assert clean_row(tv_row)["unit_price"] == 1299.0


def test_tv_quantity_is_an_int(tv_row):
    quantity = clean_row(tv_row)["quantity"]
    assert isinstance(quantity, int)
    assert quantity == 2
