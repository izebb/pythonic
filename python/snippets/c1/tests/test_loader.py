"""Loading: types, column names, folders and every kind of bad input."""

import logging
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from salesreport.errors import DataError, InputError, SchemaError
from salesreport.loader import load_sales
from salesreport.models import SalesData
from samples import HEADER, ROWS


def test_rows_become_typed_sales(sales_data: SalesData) -> None:
    first = sales_data.sales[0]
    assert len(sales_data) == 5
    assert first.order_date == date(2024, 1, 5)
    assert first.quantity == 1
    assert first.revenue == Decimal("900.00")
    assert sales_data.revenue == Decimal("1515.50")
    assert sales_data.skipped == 0


def test_columns_are_read_by_name(write_csv: Callable[..., Path]) -> None:
    reversed_file = write_csv(
        "reversed.csv", rows=[row[::-1] for row in ROWS], header=HEADER[::-1]
    )
    normal = load_sales([write_csv()])
    assert load_sales([reversed_file]).sales == normal.sales


def test_folder_gives_its_csv_files_sorted(write_csv: Callable[..., Path]) -> None:
    write_csv("monthly/b.csv")
    path = write_csv("monthly/a.csv")
    (path.parent / "notes.txt").write_text("not a report", encoding="utf-8")
    data = load_sales([path.parent])
    assert [source.name for source in data.sources] == ["a.csv", "b.csv"]
    assert len(data) == 10


def test_missing_file_is_an_input_error(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="file not found"):
        load_sales([tmp_path / "nope.csv"])


def test_empty_folder_is_an_input_error(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="no CSV files"):
        load_sales([tmp_path])


def test_non_utf8_file_is_an_input_error(tmp_path: Path) -> None:
    path = tmp_path / "latin1.csv"
    path.write_bytes(",".join(HEADER).encode() + b"\nO1,2024-01-05,S01,M\xfcnchen\n")
    with pytest.raises(InputError, match="not UTF-8"):
        load_sales([path])


def test_missing_column_is_a_schema_error(write_csv: Callable[..., Path]) -> None:
    path = write_csv(header=HEADER[:-1], rows=[row[:-1] for row in ROWS])
    with pytest.raises(SchemaError, match="missing columns: revenue"):
        load_sales([path])


def test_header_only_file_is_a_data_error(write_csv: Callable[..., Path]) -> None:
    with pytest.raises(DataError, match="no data rows"):
        load_sales([write_csv(rows=[])])


def test_zero_byte_file_is_a_data_error(tmp_path: Path) -> None:
    path = tmp_path / "empty.csv"
    path.touch()
    with pytest.raises(DataError, match="empty.csv: file is empty"):
        load_sales([path])


def test_no_valid_row_is_a_data_error_even_with_max_bad_1(
    write_csv: Callable[..., Path],
) -> None:
    rows = [list(row) for row in ROWS]
    for row in rows:
        row[HEADER.index("order_date")] = "07/01/2023"
    with pytest.raises(DataError, match=r"no valid rows \(5 invalid\)"):
        load_sales([write_csv(rows=rows)], max_bad=1.0)


def test_file_given_twice_is_read_once(
    write_csv: Callable[..., Path], caplog: pytest.LogCaptureFixture
) -> None:
    path = write_csv("monthly/a.csv")
    caplog.set_level(logging.WARNING, logger="salesreport")
    data = load_sales([path.parent, path])
    assert (len(data.sources), len(data)) == (1, 5)
    assert "is given twice; reading it once" in caplog.text


def test_byte_order_mark_is_ignored(sales_csv: Path, tmp_path: Path) -> None:
    excel_file = tmp_path / "excel.csv"
    excel_file.write_bytes(b"\xef\xbb\xbf" + sales_csv.read_bytes())  # UTF-8 BOM
    assert load_sales([excel_file]).sales == load_sales([sales_csv]).sales


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("quantity", "0"),
        ("quantity", "two"),
        ("revenue", "N/A"),
        ("revenue", "-5.00"),
        ("order_date", "07/01/2024"),
        ("product", "   "),
    ],
)
def test_bad_row_is_skipped_and_logged(
    write_csv: Callable[..., Path],
    caplog: pytest.LogCaptureFixture,
    column: str,
    value: str,
) -> None:
    rows = [list(row) for row in ROWS]
    rows[2][HEADER.index(column)] = value
    caplog.set_level(logging.WARNING, logger="salesreport")
    data = load_sales([write_csv(rows=rows)], max_bad=0.25)
    assert (len(data), data.skipped) == (4, 1)
    assert "skipped 1 invalid rows of 5" in caplog.text


def test_too_many_bad_rows_is_a_data_error(write_csv: Callable[..., Path]) -> None:
    rows = [list(row) for row in ROWS]
    rows[0][HEADER.index("quantity")] = "-1"
    with pytest.raises(DataError, match=r"1 of 5 rows \(20\.0%\) are invalid"):
        load_sales([write_csv(rows=rows)], max_bad=0.1)
