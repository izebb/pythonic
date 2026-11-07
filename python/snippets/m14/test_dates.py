from datetime import date

import pytest

from cleaning import parse_date


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("2023-01-07", date(2023, 1, 7), id="iso"),
        pytest.param("07/01/2023", date(2023, 1, 7), id="day-first"),
        pytest.param("January 7, 2023", date(2023, 1, 7), id="month-name"),
        pytest.param(" 2023-01-07 ", date(2023, 1, 7), id="spaces"),
        pytest.param("29/02/2024", date(2024, 2, 29), id="leap-day"),
    ],
)
def test_parse_date(text, expected):
    assert parse_date(text) == expected


@pytest.mark.parametrize(
    "text",
    ["2023-13-01", "31/04/2023", "01-07-2023", "", "Jan 7, 2023"],
    ids=["month-13", "april-31", "dashes", "empty", "short-month"],
)
def test_parse_date_rejects(text):
    with pytest.raises(ValueError, match="unknown date format"):
        parse_date(text)
