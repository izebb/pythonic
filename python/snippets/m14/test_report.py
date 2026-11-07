import pandas as pd
import pytest

from report import revenue_by_region


@pytest.fixture
def sales() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "region": ["North", "West", "North", "South"],
            "revenue": [224.1, 2598.0, 79.99, 29.99],
        }
    )


def test_revenue_by_region(sales):
    expected = pd.DataFrame(
        {
            "region": ["West", "North", "South"],
            "revenue": [2598.0, 304.09, 29.99],
            "lines": [1, 2, 1],
        }
    )
    pd.testing.assert_frame_equal(revenue_by_region(sales), expected)


def test_total_revenue_is_kept(sales):
    result = revenue_by_region(sales)
    assert result["revenue"].sum() == pytest.approx(sales["revenue"].sum())


def test_input_is_not_changed(sales):
    before = sales.copy()
    revenue_by_region(sales)
    pd.testing.assert_frame_equal(sales, before)


def test_empty_input_gives_empty_report():
    empty = pd.DataFrame(
        {"region": pd.Series([], dtype="str"), "revenue": pd.Series([], dtype=float)}
    )
    result = revenue_by_region(empty)
    assert result.empty
    assert list(result.columns) == ["region", "revenue", "lines"]
