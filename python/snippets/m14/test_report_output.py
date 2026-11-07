from pathlib import Path

from report import data_dir, print_summary


def test_print_summary(capsys):
    print_summary({"read": 1200, "duplicates": 36})
    captured = capsys.readouterr()
    assert captured.out == "read          1,200\nduplicates       36\n"
    assert captured.err == ""


def test_data_dir_default(monkeypatch):
    monkeypatch.delenv("SALES_DATA_DIR", raising=False)
    assert data_dir() == Path("data")


def test_data_dir_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("SALES_DATA_DIR", str(tmp_path))
    assert data_dir() == tmp_path
