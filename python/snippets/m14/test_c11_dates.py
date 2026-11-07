from datetime import date

import pytest

from cleaning import parse_date

JAN_7 = date(2023, 1, 7)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("2023-01-07", JAN_7, id="iso"),
        pytest.param("07/01/2023", JAN_7, id="day-first"),
        pytest.param("January 7, 2023", JAN_7, id="month-name"),
        pytest.param("31/12/2024", date(2024, 12, 31), id="year-end"),
    ],
)
def test_parse_date(text, expected):
    assert parse_date(text) == expected
