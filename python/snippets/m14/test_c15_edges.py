from pathlib import Path

import pytest

from cleaning import clean_file

HEADER = "order_id,order_date,region,product,unit_price,quantity,discount\n"
ROW = "O000005,2023-01-01,East,Weeknight Kitchen Cookbook,$29.99,1,0.0\n"


def write_raw(folder: Path, lines: list[str]) -> Path:
    path = folder / "raw.csv"
    path.write_text(HEADER + "".join(lines), encoding="utf-8")
    return path


def test_header_only_file(tmp_path):
    out = tmp_path / "clean.csv"
    counts = clean_file(write_raw(tmp_path, []), out)
    assert counts == {"read": 0, "duplicates": 0, "bad_quantity": 0, "written": 0}
    assert len(out.read_text(encoding="utf-8").splitlines()) == 1


def test_three_copies_of_one_row(tmp_path):
    counts = clean_file(write_raw(tmp_path, [ROW] * 3), tmp_path / "clean.csv")
    assert counts["duplicates"] == 2
    assert counts["written"] == 1


def test_unknown_region_stops_the_run(tmp_path):
    bad = ROW.replace("East", "Mars")
    with pytest.raises(ValueError, match="unknown region: 'Mars'"):
        clean_file(write_raw(tmp_path, [bad]), tmp_path / "clean.csv")
