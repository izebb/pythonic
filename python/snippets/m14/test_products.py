import pytest

from cleaning import clean_product


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Wireless Earbuds", "Wireless Earbuds"),
        ("  Air Purifier", "Air Purifier"),
        ("Fitness Tracker ", "Fitness Tracker"),
        ("Espresso  Machine", "Espresso Machine"),
    ],
)
def test_clean_product(raw, expected):
    assert clean_product(raw) == expected
