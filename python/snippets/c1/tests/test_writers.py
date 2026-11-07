"""Writers: the registry, each format's content and safe file writing."""

import csv
import errno
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

import pytest

from salesreport.config import GroupBy, ReportConfig
from salesreport.errors import OutputError
from salesreport.loader import load_sales
from salesreport.models import SalesData
from salesreport.report import Report, build_report
from salesreport.writers import (
    ReportWriter,
    get_writer,
    register,
    writer_names,
)
from samples import HEADER, ROWS


@pytest.fixture
def report(sales_data: SalesData) -> Report:
    return build_report(sales_data, ReportConfig())


def full_disk(fd: int) -> None:
    """A stand-in for os.fsync that fails as a full disk does."""
    raise OSError(errno.ENOSPC, "No space left on device")


def test_registry_holds_three_formats() -> None:
    assert writer_names() == ["csv", "json", "markdown"]


@pytest.mark.parametrize("name", writer_names())
def test_every_writer_saves_what_it_renders(
    report: Report, tmp_path: Path, name: str
) -> None:
    writer = get_writer(name)
    path = tmp_path / "out" / f"report{writer.suffix}"  # write() makes the folder
    writer.write(report, path)
    assert path.read_text(encoding="utf-8") == writer.render(report)
    assert list(path.parent.iterdir()) == [path]  # no temporary file is left


def test_csv_has_one_row_per_group(report: Report) -> None:
    rows = list(csv.DictReader(get_writer("csv").render(report).splitlines()))
    assert [row["group"] for row in rows] == ["Electronics", "Clothing", "Books"]
    assert rows[0]["revenue"] == "1350.50"
    assert rows[0]["share"] == "0.8911"


def test_json_has_settings_totals_and_rows(report: Report) -> None:
    document = json.loads(get_writer("json").render(report))
    assert document["group_by"] == "category"
    assert document["total_revenue"] == 1515.5
    assert len(document["rows"]) == 3


def test_markdown_is_an_aligned_table(report: Report) -> None:
    lines = get_writer("markdown").render(report).splitlines()
    assert lines[0] == "## Revenue by category"
    table = [line for line in lines if line.startswith("|")]
    assert len({len(line) for line in table}) == 1  # every line has the same width
    assert lines[-1] == "5 sales lines, revenue 1,515.50 USD"


def test_existing_file_is_kept_unless_overwrite(report: Report, tmp_path: Path) -> None:
    path = tmp_path / "report.csv"
    path.write_text("old", encoding="utf-8")
    writer = get_writer("csv")
    with pytest.raises(OutputError, match="already exists"):
        writer.write(report, path)
    assert path.read_text(encoding="utf-8") == "old"
    writer.write(report, path, overwrite=True)
    assert path.read_text(encoding="utf-8").startswith("period,rank,group")


def test_failed_write_keeps_the_old_file(
    report: Report, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "report.csv"
    path.write_text("old", encoding="utf-8")
    monkeypatch.setattr(os, "fsync", full_disk)
    with pytest.raises(OutputError, match="No space left on device"):
        get_writer("csv").write(report, path, overwrite=True)
    assert path.read_text(encoding="utf-8") == "old"
    assert list(tmp_path.glob(".*.tmp")) == []


def test_markdown_escapes_a_pipe_in_a_group(write_csv: Callable[..., Path]) -> None:
    rows = [list(row) for row in ROWS]
    rows[0][HEADER.index("product")] = "USB-C|HDMI Cable"
    data = load_sales([write_csv(rows=rows)])
    text = get_writer("markdown").render(
        build_report(data, ReportConfig(group_by=GroupBy.PRODUCT))
    )
    assert r"| USB-C\|HDMI Cable |" in text


def test_unknown_format_lists_the_choices() -> None:
    with pytest.raises(ValueError, match="choose from: csv, json, markdown"):
        get_writer("xlsx")


def test_registry_rejects_a_duplicate_name() -> None:
    with pytest.raises(ValueError, match="already registered"):

        @register
        class OtherCsv(ReportWriter):
            name: ClassVar[str] = "csv"
            suffix: ClassVar[str] = ".csv"
            description: ClassVar[str] = "a second csv writer"

            def render(self, report: Report) -> str:
                return ""
