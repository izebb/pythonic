import pytest

from validate import REQUIRED, validate_row


def test_clean_row_has_no_problems(clean_row):
    assert validate_row(clean_row) == []


@pytest.mark.parametrize("token", ["", "N/A", "-"], ids=["empty", "n/a", "dash"])
@pytest.mark.parametrize("field", REQUIRED)
def test_missing_tokens(make_row, field, token):
    assert f"missing {field}" in validate_row(make_row(**{field: token}))


@pytest.mark.parametrize(
    ("region", "problem"),
    [
        ("north", "region needs cleaning"),
        (" West ", "region needs cleaning"),
        ("SOUTH", "region needs cleaning"),
        ("Mars", "unknown region"),
    ],
)
def test_region_problems(make_row, region, problem):
    assert validate_row(make_row(region=region)) == [problem]


@pytest.mark.parametrize(
    "text", ["07/01/2023", "January 7, 2023", " 2023-01-07 "], ids=str.strip
)
def test_accepted_date_formats(make_row, text):
    assert validate_row(make_row(order_date=text)) == []


@pytest.mark.parametrize("text", ["2023-13-01", "01-07-2023", "Jan 7, 2023"])
def test_bad_dates(make_row, text):
    assert validate_row(make_row(order_date=text)) == ["bad date"]


@pytest.mark.parametrize("name", ["  Air Purifier", "Air Purifier ", "Air  Purifier"])
def test_product_needs_cleaning(make_row, name):
    assert validate_row(make_row(product=name)) == ["product needs cleaning"]


@pytest.mark.parametrize("quantity", ["0", "-2", "101", "999"])
def test_bad_quantity(make_row, quantity):
    assert "bad quantity" in validate_row(make_row(quantity=quantity))


def test_bad_price(make_row):
    assert validate_row(make_row(unit_price="$12.x0")) == ["bad price"]


def test_thousands_separator_is_a_valid_price(make_row):
    row = make_row(unit_price="$1,299.00", revenue="1169.1")
    assert validate_row(row) == []


def test_revenue_mismatch(make_row):
    assert validate_row(make_row(revenue="249.0")) == ["revenue mismatch"]


def test_no_revenue_check_without_a_discount(make_row):
    assert validate_row(make_row(discount="N/A", revenue="1.0")) == ["missing discount"]


def test_problems_come_in_a_fixed_order(make_row):
    row = make_row(customer_id="N/A", region="north", quantity="0")
    assert validate_row(row) == [
        "missing customer_id",
        "region needs cleaning",
        "bad quantity",
        "revenue mismatch",
    ]
