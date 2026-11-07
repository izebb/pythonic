import csv

from cleaning import clean_file


def test_counts(raw_csv, tmp_path):
    counts = clean_file(raw_csv, tmp_path / "clean.csv")
    assert counts == {"read": 6, "duplicates": 1, "bad_quantity": 1, "written": 4}


def test_written_rows(raw_csv, tmp_path):
    out = tmp_path / "clean.csv"
    clean_file(raw_csv, out)
    with out.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [row["order_id"] for row in rows] == [
        "O000133",
        "O000145",
        "O001806",
        "O002353",
    ]
    assert rows[0]["region"] == "North"
    assert rows[1]["unit_price"] == "1299.0"
    assert rows[2]["region"] == ""  # None is written as an empty cell
    assert rows[3]["order_date"] == "2023-06-09"
    assert rows[3]["product"] == "Electric Toothbrush"


def test_input_file_is_unchanged(raw_csv, tmp_path):
    before = raw_csv.read_text(encoding="utf-8")
    clean_file(raw_csv, tmp_path / "clean.csv")
    assert raw_csv.read_text(encoding="utf-8") == before
