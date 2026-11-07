"""Report settings: the grouping column, the period, the top N and a year."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class GroupBy(StrEnum):
    """The columns a report can group by. The value is the CSV column name."""

    CATEGORY = "category"
    PRODUCT = "product"
    REGION = "region"
    CHANNEL = "channel"
    STORE = "store_id"


class Period(StrEnum):
    """The time buckets of a report."""

    ALL = "all"
    YEAR = "year"
    QUARTER = "quarter"
    MONTH = "month"

    def label(self, day: date) -> str:
        """Return the bucket of a date, for example '2024-Q3'."""
        match self:
            case Period.ALL:
                return "all"
            case Period.YEAR:
                return str(day.year)
            case Period.QUARTER:
                return f"{day.year}-Q{(day.month - 1) // 3 + 1}"
            case Period.MONTH:
                return f"{day:%Y-%m}"


@dataclass(frozen=True, slots=True, kw_only=True)
class ReportConfig:
    """What one report shows. Frozen, so a report cannot change its settings."""

    group_by: GroupBy = GroupBy.CATEGORY
    period: Period = Period.ALL
    top: int | None = None  # None keeps every group
    year: int | None = None  # None keeps every year

    def __post_init__(self) -> None:
        if self.top is not None and self.top < 1:
            raise ValueError(f"top must be at least 1, got {self.top}")

    @property
    def title(self) -> str:
        parts = [f"Revenue by {self.group_by}"]
        if self.period is not Period.ALL:
            parts.append(f"per {self.period}")
        if self.year is not None:
            parts.append(f"in {self.year}")
        if self.top is not None:
            parts.append(f"(top {self.top})")
        return " ".join(parts)
