from pathlib import Path

import pytest

from validate import main, print_report, validate_file

# The course folder holds both salescheck/ and data/.
RAW = Path(__file__).resolve().parents[2] / "data" / "sales_raw.csv"


def test_counts_rows_duplicates_and_problems(write_csv, clean_row, make_row):
    path = write_csv([clean_row, clean_row, make_row(region="north")])
    counts = validate_file(path)
    assert counts == {"rows": 3, "duplicates": 1, "region needs cleaning": 1}


def test_clean_file_has_no_problems(write_csv, clean_row):
    assert validate_file(write_csv([clean_row])) == {"rows": 1, "duplicates": 0}


def test_values_with_commas_survive_the_file(write_csv, make_row):
    row = make_row(
        order_date="January 1, 2023", unit_price="$1,299.00", revenue="1169.1"
    )
    assert validate_file(write_csv([row])) == {"rows": 1, "duplicates": 0}


def test_report_order(capsys):
    counts = {"rows": 5, "duplicates": 1, "bad date": 2, "missing region": 3}
    print_report(counts)
    assert capsys.readouterr().out.splitlines() == [
        "rows                         5",
        "duplicates                   1",
        "missing region               3",
        "bad date                     2",
    ]


def test_main_prints_the_report(write_csv, clean_row, capsys):
    assert main([str(write_csv([clean_row]))]) == 0
    assert capsys.readouterr().out.startswith("rows")


def test_main_rejects_a_missing_file(tmp_path, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main([str(tmp_path / "missing.csv")])
    assert excinfo.value.code == 2
    assert "file not found" in capsys.readouterr().err


@pytest.mark.slow
def test_real_file_matches_the_data_dictionary():
    assert validate_file(RAW) == {
        "rows": 1200,
        "duplicates": 36,
        "region needs cleaning": 259,
        "product needs cleaning": 95,
        "missing discount": 24,
        "missing customer_id": 23,
        "missing channel": 17,
        "missing region": 17,
        "bad quantity": 10,
        "missing unit_price": 10,
        "revenue mismatch": 10,
    }
