import csv


def test_write_and_read_back(tmp_path):
    path = tmp_path / "regions.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["region", "lines"], ["North", "291"]])
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert rows == [{"region": "North", "lines": "291"}]
    assert [p.name for p in tmp_path.iterdir()] == ["regions.csv"]
