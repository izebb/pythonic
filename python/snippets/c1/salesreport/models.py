"""Record types: one sales line, and the lines loaded from a set of files."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Sale:
    """One order line. An optional column is None when its file lacks it."""

    order_id: str
    order_date: date
    category: str
    product: str
    quantity: int
    revenue: Decimal
    region: str | None = None
    channel: str | None = None
    store_id: str | None = None


@dataclass(frozen=True, slots=True)
class SalesData:
    """The valid lines of one or more files, and how many lines were skipped."""

    sales: tuple[Sale, ...]
    columns: frozenset[str]  # the columns that every file has
    sources: tuple[Path, ...]
    skipped: int = 0

    def __len__(self) -> int:
        return len(self.sales)

    @property
    def revenue(self) -> Decimal:
        return sum((sale.revenue for sale in self.sales), Decimal(0))
