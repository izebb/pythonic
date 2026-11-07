"""The report engine: grouping, periods, ranking, top N and filters."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from salesreport.config import GroupBy, Period, ReportConfig
from salesreport.errors import DataError, SchemaError
from salesreport.loader import load_sales
from salesreport.models import SalesData
from salesreport.report import Summary, build_report, summarize
from samples import HEADER, ROWS


def test_groups_are_ranked_by_revenue(sales_data: SalesData) -> None:
    report = build_report(sales_data, ReportConfig())
    summary = [(row.rank, row.group, row.orders, row.revenue) for row in report]
    assert summary == [
        (1, "Electronics", 2, Decimal("1350.50")),
        (2, "Clothing", 1, Decimal("120.00")),
        (3, "Books", 2, Decimal("45.00")),
    ]
    assert report.total_revenue == Decimal("1515.50")
    assert report.lines == 5


@pytest.mark.parametrize(
    ("period", "label"),
    [
        (Period.ALL, "all"),
        (Period.YEAR, "2024"),
        (Period.QUARTER, "2024-Q3"),
        (Period.MONTH, "2024-08"),
    ],
)
def test_period_labels(period: Period, label: str) -> None:
    assert period.label(date(2024, 8, 31)) == label


def test_shares_add_up_to_one_in_each_period(sales_data: SalesData) -> None:
    report = build_report(sales_data, ReportConfig(period=Period.MONTH))
    for period in {row.period for row in report}:
        shares = [row.share for row in report if row.period == period]
        assert sum(shares) == pytest.approx(1.0)


def test_top_n_applies_to_each_period(sales_data: SalesData) -> None:
    config = ReportConfig(period=Period.YEAR, top=1)
    report = build_report(sales_data, config)
    assert [(row.period, row.group) for row in report] == [
        ("2023", "Books"),
        ("2024", "Electronics"),
    ]


def test_ties_are_broken_by_name(write_csv: Callable[..., Path]) -> None:
    rows = [
        ("O1", "2024-01-05", "S01", "North", "store", "Mug", "Home", "1", "10.00"),
        ("O2", "2024-01-05", "S01", "North", "store", "Atlas", "Books", "1", "10.00"),
    ]
    report = build_report(load_sales([write_csv(rows=rows)]), ReportConfig())
    assert [row.group for row in report] == ["Books", "Home"]


def test_year_filter_keeps_one_year(sales_data: SalesData) -> None:
    report = build_report(sales_data, ReportConfig(year=2023))
    assert (report.lines, report.total_revenue) == (1, Decimal("15.00"))


def test_year_without_sales_is_a_data_error(sales_data: SalesData) -> None:
    with pytest.raises(DataError, match="no sales lines in 2022"):
        build_report(sales_data, ReportConfig(year=2022))


def test_missing_group_column_is_a_schema_error(
    write_csv: Callable[..., Path],
) -> None:
    keep = [i for i, name in enumerate(HEADER) if name != "channel"]
    path = write_csv(
        header=[HEADER[i] for i in keep], rows=[[row[i] for i in keep] for row in ROWS]
    )
    with pytest.raises(SchemaError, match="cannot group by channel"):
        build_report(load_sales([path]), ReportConfig(group_by=GroupBy.CHANNEL))


def test_empty_data_has_a_clear_message() -> None:
    empty = SalesData(sales=(), columns=frozenset({"category"}), sources=())
    with pytest.raises(DataError, match="^no sales lines$"):
        build_report(empty, ReportConfig())
    with pytest.raises(DataError, match="^no sales lines$"):
        summarize(empty)


def test_summary_counts_distinct_orders(sales_data: SalesData) -> None:
    assert summarize(sales_data) == Summary(
        files=1,
        lines=5,
        skipped=0,
        orders=4,
        units=8,
        revenue=Decimal("1515.50"),
        first_date=date(2023, 12, 30),
        last_date=date(2024, 4, 1),
    )


def test_config_rejects_top_below_one() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        ReportConfig(top=0)


def test_config_title_names_every_setting() -> None:
    config = ReportConfig(group_by=GroupBy.REGION, period=Period.YEAR, top=2)
    assert config.title == "Revenue by region per year (top 2)"
