import pytest

from cleaning import normalize_region


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("north", "North"),
        ("SOUTH", "South"),
        (" East ", "East"),
        ("West  ", "West"),
        ("N/A", None),
    ],
)
def test_normalize_region(raw, expected):
    assert normalize_region(raw) == expected
