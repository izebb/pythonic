"""Report writers: one class per output format, found by name in a registry."""

import csv
import io
import json
import logging
import os
import tempfile
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO, ClassVar

from .errors import OutputError
from .report import Report, ReportRow

log = logging.getLogger(__name__)

FIELDS = ("period", "rank", "group", "orders", "units", "revenue", "share")


class ReportWriter(ABC):
    """Turn a Report into text (render) and save it to a file (write)."""

    name: ClassVar[str]  # the value of --format
    suffix: ClassVar[str]
    description: ClassVar[str]

    @abstractmethod
    def render(self, report: Report) -> str:
        """Return the whole report as text."""

    def write(self, report: Report, path: Path, *, overwrite: bool = False) -> None:
        """Render the report and save it. Never leave a half-written file."""
        if path.exists() and not overwrite:
            raise OutputError(f"{path} already exists (use --force to replace it)")
        content = self.render(report)
        try:
            with atomic_write(path) as file:
                file.write(content)
        except OSError as exc:
            raise OutputError(f"cannot write {path}: {exc.strerror}") from exc
        log.info("wrote %s: %d rows as %s", path, len(report), self.name)


WRITERS: dict[str, type[ReportWriter]] = {}


def register[W: type[ReportWriter]](cls: W) -> W:
    """Class decorator: add a writer to WRITERS under its name."""
    if cls.name in WRITERS:
        raise ValueError(f"format {cls.name!r} is already registered")
    WRITERS[cls.name] = cls
    return cls


def writer_names() -> list[str]:
    return sorted(WRITERS)


def get_writer(name: str) -> ReportWriter:
    """Factory: return a new writer for a format name."""
    try:
        return WRITERS[name]()
    except KeyError:
        known = ", ".join(writer_names())
        raise ValueError(f"unknown format {name!r}; choose from: {known}") from None


@contextmanager
def atomic_write(path: Path) -> Iterator[IO[str]]:
    """Write to a unique temporary file, then rename it over the target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    file = tempfile.NamedTemporaryFile(  # closed by the "with file" below
        "w",
        encoding="utf-8",
        newline="",
        dir=path.parent,  # same folder, so the rename stays on one disk
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    )
    temporary = Path(file.name)
    try:
        with file:
            yield file
            file.flush()
            os.fsync(file.fileno())  # the bytes are on disk before the rename
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def as_record(row: ReportRow) -> dict[str, str | int | float]:
    """Return a row as plain JSON-ready values."""
    return {
        "period": row.period,
        "rank": row.rank,
        "group": row.group,
        "orders": row.orders,
        "units": row.units,
        "revenue": float(row.revenue),
        "share": round(row.share, 4),
    }


@register
class CsvWriter(ReportWriter):
    name = "csv"
    suffix = ".csv"
    description = "one row per group, for spreadsheets and pandas"

    def render(self, report: Report) -> str:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in report:
            writer.writerow(as_record(row) | {"revenue": f"{row.revenue:.2f}"})
        return buffer.getvalue()


@register
class JsonWriter(ReportWriter):
    name = "json"
    suffix = ".json"
    description = "settings, totals and rows, for other programs"

    def render(self, report: Report) -> str:
        config = report.config
        document = {
            "title": report.title,
            "group_by": config.group_by.value,
            "period": config.period.value,
            "top": config.top,
            "year": config.year,
            "lines": report.lines,
            "total_revenue": float(report.total_revenue),
            "rows": [as_record(row) for row in report],
        }
        return json.dumps(document, indent=2) + "\n"


@register
class MarkdownWriter(ReportWriter):
    name = "markdown"
    suffix = ".md"
    description = "an aligned table, for the terminal, wikis and pull requests"

    RIGHT: ClassVar[frozenset[str]] = frozenset(FIELDS) - {"period", "group"}

    def render(self, report: Report) -> str:
        body = [
            [
                row.period,
                str(row.rank),
                row.group.replace("|", r"\|"),  # a bare | would end the cell
                f"{row.orders:,}",
                f"{row.units:,}",
                f"{row.revenue:,.2f}",
                f"{row.share:.1%}",
            ]
            for row in report
        ]
        widths = [max(map(len, column)) for column in zip(FIELDS, *body, strict=True)]

        def line(cells: list[str] | tuple[str, ...]) -> str:
            padded = [
                cell.rjust(width) if name in self.RIGHT else cell.ljust(width)
                for name, cell, width in zip(FIELDS, cells, widths, strict=True)
            ]
            return "| " + " | ".join(padded) + " |"

        rule = [
            "-" * (width + 1) + ":" if name in self.RIGHT else "-" * (width + 2)
            for name, width in zip(FIELDS, widths, strict=True)
        ]
        lines = [
            f"## {report.title}",
            "",
            line(FIELDS),
            "|" + "|".join(rule) + "|",
            *(line(cells) for cells in body),
            "",
            f"{report.lines:,} sales lines, revenue {report.total_revenue:,.2f} USD",
        ]
        return "\n".join(lines) + "\n"
