import pytest

from x05_cli import main


def test_cleans_a_file(raw_csv, tmp_path, capsys):
    out = tmp_path / "clean.csv"
    assert main([str(raw_csv), str(out)]) == 0
    assert out.is_file()
    assert capsys.readouterr().out.splitlines()[-1] == "written           4"


def test_missing_file_exits_with_code_2(tmp_path, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main([str(tmp_path / "missing.csv"), str(tmp_path / "clean.csv")])
    assert excinfo.value.code == 2
    assert "file not found" in capsys.readouterr().err


def test_no_arguments_prints_usage(capsys):
    with pytest.raises(SystemExit):
        main([])
    assert capsys.readouterr().err.startswith("usage:")
