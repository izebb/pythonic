import pytest

from x02_quantity import parse_quantity


@pytest.mark.parametrize(("text", "expected"), [("1", 1), (" 3 ", 3), ("100", 100)])
def test_valid_quantities(text, expected):
    assert parse_quantity(text) == expected


@pytest.mark.parametrize("text", ["0", "-2", "101", "999"])
def test_out_of_range(text):
    with pytest.raises(ValueError, match="out of range"):
        parse_quantity(text)


@pytest.mark.parametrize("text", ["2.5", "two", ""])
def test_not_a_whole_number(text):
    with pytest.raises(ValueError, match="not a whole number"):
        parse_quantity(text)


def test_custom_limits():
    assert parse_quantity("500", high=1000) == 500
