from cleaning import CLEAN_COLUMNS, clean_file


def test_output_starts_with_header(raw_csv, tmp_path):
    out = tmp_path / "clean.csv"
    clean_file(raw_csv, out)
    first_line = out.read_text(encoding="utf-8").splitlines()[0]
    assert first_line == ",".join(CLEAN_COLUMNS)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["clean.csv", "sales_raw.csv"]
