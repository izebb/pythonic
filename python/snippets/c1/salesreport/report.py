"""Aggregate sales lines into a ranked revenue report."""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from .config import ReportConfig
from .errors import DataError, SchemaError
from .models import SalesData

CENT = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class ReportRow:
    """One group in one period."""

    period: str
    rank: int
    group: str
    orders: int
    units: int
    revenue: Decimal
    share: float  # share of the period's revenue, from 0 to 1


@dataclass(frozen=True, slots=True)
class Report:
    """The result of build_report(): the settings, the rows and the totals."""

    config: ReportConfig
    rows: tuple[ReportRow, ...]
    total_revenue: Decimal
    lines: int  # sales lines after the year filter

    def __len__(self) -> int:
        return len(self.rows)

    def __iter__(self) -> Iterator[ReportRow]:
        return iter(self.rows)

    @property
    def title(self) -> str:
        return self.config.title


@dataclass(frozen=True, slots=True)
class Summary:
    """The headline numbers of a set of sales lines."""

    files: int
    lines: int
    skipped: int
    orders: int
    units: int
    revenue: Decimal
    first_date: date
    last_date: date


def summarize(data: SalesData) -> Summary:
    """Return the headline numbers. Orders are distinct order ids, not lines."""
    if not data.sales:
        raise DataError("no sales lines")
    dates = [sale.order_date for sale in data.sales]
    return Summary(
        files=len(data.sources),
        lines=len(data),
        skipped=data.skipped,
        orders=len({sale.order_id for sale in data.sales}),
        units=sum(sale.quantity for sale in data.sales),
        revenue=data.revenue.quantize(CENT),
        first_date=min(dates),
        last_date=max(dates),
    )


@dataclass
class Totals:
    """Running totals of one group while the lines are counted."""

    orders: set[str] = field(default_factory=set)
    units: int = 0
    revenue: Decimal = Decimal(0)


def build_report(data: SalesData, config: ReportConfig) -> Report:
    """Group the lines by period and column, then rank each period's groups."""
    column = config.group_by.value
    if column not in data.columns:
        raise SchemaError(f"cannot group by {column}: the input has no such column")
    sales = [
        sale
        for sale in data.sales
        if config.year is None or sale.order_date.year == config.year
    ]
    if not sales:
        where = "" if config.year is None else f" in {config.year}"
        raise DataError(f"no sales lines{where}")

    cells: defaultdict[str, defaultdict[str, Totals]] = defaultdict(
        lambda: defaultdict(Totals)
    )
    for sale in sales:
        group = getattr(sale, column) or "(missing)"
        cell = cells[config.period.label(sale.order_date)][group]
        cell.orders.add(sale.order_id)
        cell.units += sale.quantity
        cell.revenue += sale.revenue

    rows: list[ReportRow] = []
    for period in sorted(cells):
        groups = cells[period]
        period_revenue = sum((t.revenue for t in groups.values()), Decimal(0))
        # Largest revenue first; the name breaks ties, so the order is stable.
        ranked = sorted(groups.items(), key=lambda item: (-item[1].revenue, item[0]))
        for rank, (group, t) in enumerate(ranked[: config.top], start=1):
            share = float(t.revenue / period_revenue) if period_revenue else 0.0
            rows.append(
                ReportRow(
                    period=period,
                    rank=rank,
                    group=group,
                    orders=len(t.orders),
                    units=t.units,
                    revenue=t.revenue.quantize(CENT),
                    share=share,
                )
            )
    total = sum((sale.revenue for sale in sales), Decimal(0)).quantize(CENT)
    return Report(
        config=config, rows=tuple(rows), total_revenue=total, lines=len(sales)
    )
