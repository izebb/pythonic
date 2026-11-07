"""The command line, called in-process through main(argv)."""

import errno
import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from salesreport import __version__
from salesreport.cli import main
from salesreport.errors import ExitCode
from samples import HEADER, ROWS


def test_report_prints_markdown(
    sales_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["report", str(sales_csv), "--top", "1"]) == ExitCode.OK
    out, err = capsys.readouterr()
    assert out.startswith("## Revenue by category (top 1)")
    assert "Electronics" in out
    assert "Books" not in out
    assert err == ""


def test_report_writes_json_file(
    sales_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "out" / "region.json"
    args = ["report", str(sales_csv), "--by", "region", "--format", "json"]
    assert main([*args, "-o", str(target)]) == ExitCode.OK
    assert capsys.readouterr().out == f"wrote 3 rows to {target}\n"
    rows = json.loads(target.read_text(encoding="utf-8"))["rows"]
    assert rows[0]["group"] == "North"


def test_summary_prints_headline_numbers(
    sales_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["summary", str(sales_csv)]) == ExitCode.OK
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].split() == ["sales", "lines", "5"]
    assert "1,515.50" in lines[5]


def test_missing_file_exits_with_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.csv"
    assert main(["summary", str(missing)]) == ExitCode.DATA_ERROR
    assert capsys.readouterr().err == f"salesreport: error: file not found: {missing}\n"


@pytest.mark.parametrize("command", ["summary", "report"])
def test_no_valid_row_exits_with_1(
    write_csv: Callable[..., Path], capsys: pytest.CaptureFixture[str], command: str
) -> None:
    rows = [list(row) for row in ROWS]
    for row in rows:
        row[HEADER.index("quantity")] = "0"
    path = write_csv(rows=rows)
    assert main([command, str(path), "--max-bad", "1"]) == ExitCode.DATA_ERROR
    assert capsys.readouterr().err == (
        "salesreport: error: the input has no valid rows (5 invalid); -vv lists them\n"
    )


def test_write_failure_exits_with_3(
    sales_csv: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def full_disk(fd: int) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "fsync", full_disk)
    target = tmp_path / "report.md"
    assert main(["report", str(sales_csv), "-o", str(target)]) == 3
    message = f"salesreport: error: cannot write {target}: No space left on device\n"
    assert capsys.readouterr().err == message
    assert not target.exists()


def test_existing_output_exits_with_3(
    sales_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["report", str(sales_csv), "-o", str(sales_csv)])
    assert code == ExitCode.OUTPUT_ERROR
    assert "already exists" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("option", "message"),
    [
        (["--top", "0"], "must be at least 1, got 0"),
        (["--top", "three"], "not a whole number: 'three'"),
        (["--max-bad", "2"], "must be from 0 to 1, got 2.0"),
        (["--by", "city"], "invalid choice: 'city'"),
    ],
)
def test_bad_option_is_a_usage_error(
    sales_csv: Path,
    capsys: pytest.CaptureFixture[str],
    option: list[str],
    message: str,
) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["report", str(sales_csv), *option])
    assert stop.value.code == ExitCode.USAGE_ERROR
    assert message in capsys.readouterr().err


def test_verbose_logs_to_stderr(
    sales_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["summary", str(sales_csv)])
    assert capsys.readouterr().err == ""
    main(["summary", str(sales_csv), "-v"])
    assert "INFO salesreport.loader: read" in capsys.readouterr().err


def test_verbose_works_before_the_command(
    sales_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["-v", "summary", str(sales_csv)])
    assert "INFO salesreport.loader: read" in capsys.readouterr().err


def test_very_verbose_lists_each_skipped_row(
    write_csv: Callable[..., Path], capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [list(row) for row in ROWS]
    rows[2][HEADER.index("quantity")] = "-1"  # file line 4: line 1 is the header
    path = write_csv(rows=rows)
    assert main(["summary", str(path), "--max-bad", "0.5", "-vv"]) == ExitCode.OK
    err = capsys.readouterr().err
    assert f"DEBUG salesreport.loader: {path}:4: quantity must be at least 1" in err
    assert "WARNING salesreport.loader: skipped 1 invalid rows of 5" in err


def test_closed_pipe_exits_quietly(write_csv: Callable[..., Path]) -> None:
    # 3,000 products give about 300 KB of output, more than a pipe buffer holds.
    rows = [
        (f"O{i}", "2024-01-05", "S01", "North", "store", f"P{i:04d}", "Home", "1", "1")
        for i in range(3_000)
    ]
    path = write_csv(rows=rows)
    project = Path(__file__).resolve().parents[1]
    command = [sys.executable, "-m", "salesreport", "report", str(path), "--by"]
    with subprocess.Popen(
        [*command, "product"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=os.environ | {"PYTHONPATH": str(project)},
    ) as process:
        assert process.stdout is not None and process.stderr is not None
        first_line = process.stdout.readline()
        process.stdout.close()  # what "| head -n 1" does after one line
        errors = process.stderr.read()
    assert first_line == "## Revenue by product\n"
    assert process.returncode == ExitCode.PIPE_CLOSED
    assert errors == ""


def test_formats_lists_the_registry(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["formats"]) == ExitCode.OK
    names = [line.split()[0] for line in capsys.readouterr().out.splitlines()]
    assert names == ["csv", "json", "markdown"]


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out == f"salesreport {__version__}\n"
