"""Tests for the MDX parser and the code-block verifier."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import pytest

import mdxtools
import verify_docs

FENCE = "```"


def mdx(body: str) -> str:
    """Build an MDX page; ``~~~`` in ``body`` stands for a code fence."""
    text = re.sub(
        r"^(\s*)~~~(?=[a-z]|$)", r"\1" + FENCE, textwrap.dedent(body), flags=re.M
    )
    return "---\ntitle: Test\ndescription: Test page\n---\n\n" + text


@pytest.fixture
def run_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    generated = tmp_path / "generated"
    monkeypatch.setattr(verify_docs, "GENERATED_DIR", generated)

    def _run(body: str, name: str = "lesson.mdx", lint: bool = False):
        page = tmp_path / name
        page.write_text(mdx(body), encoding="utf-8")
        return verify_docs.verify_page(page, max_seconds=60, lint=lint, cache=None)

    return _run


# --- parser ------------------------------------------------------------------
def test_parse_meta_flags_and_markers() -> None:
    flags = mdxtools.parse_meta(
        'title="Clean data" norun raises=ValueError {2-3} ins={4} args="a b"'
    )
    assert flags["title"] == "Clean data"
    assert flags["norun"] is True
    assert flags["raises"] == "ValueError"
    assert flags["ins"] == "{4}"
    assert flags["args"] == "a b"
    assert flags["markers"] == ["{2-3}"]


def test_parser_finds_blocks_inside_details_with_context() -> None:
    page = mdxtools.parse_text(
        mdx(
            """
            ## Exercises

            ### M01-W01 · First

            <details>
            <summary>Solution</summary>

            ~~~python
            print(1)
            ~~~

            </details>

              ~~~text title="Output"
              1
              ~~~
            """
        )
    )
    assert [b.lang for b in page.blocks] == ["python", "text"]
    first, second = page.blocks
    assert first.details == ["Solution"]
    assert first.in_solution
    assert first.h2 == "Exercises" and first.h3 == "M01-W01 · First"
    assert second.is_output and second.content == "1"
    assert [h.text for h in page.headings] == ["Exercises", "M01-W01 · First"]


def test_headings_inside_code_are_ignored() -> None:
    page = mdxtools.parse_text(mdx("~~~python\n# not a heading\nx = 1\n~~~\n"))
    assert page.headings == []


def test_page_kind_from_name_and_frontmatter(tmp_path: Path) -> None:
    exercises = tmp_path / "exercises.mdx"
    exercises.write_text(mdx("text"), encoding="utf-8")
    assert mdxtools.parse_file(exercises).kind == "sections"
    project = tmp_path / "project.mdx"
    project.write_text(
        "---\ntitle: P\ndescription: d\nverify: page\n---\n", encoding="utf-8"
    )
    assert mdxtools.parse_file(project).kind == "page"


def test_normalize_output_strips_trailing_whitespace() -> None:
    assert mdxtools.normalize_output("a  \nb\t\n\n\n") == "a\nb"


# --- verifier ----------------------------------------------------------------
def test_matching_output_passes(run_page) -> None:
    result = run_page(
        """
        ~~~python
        total = 2 + 3
        print(total)
        ~~~

        ~~~text title="Output"
        5
        ~~~

        ~~~python
        print(total * 2)
        ~~~

        ~~~text title="Output"
        10
        ~~~
        """
    )
    assert result.ok, result.failures
    assert result.blocks_run == 2


def test_wrong_output_fails_with_diff(run_page) -> None:
    result = run_page(
        """
        ~~~python
        print(2 + 2)
        ~~~

        ~~~text title="Output"
        5
        ~~~
        """
    )
    assert not result.ok
    assert "output differs" in result.failures[0]
    assert "+4" in result.failures[0]


def test_missing_output_block_fails(run_page) -> None:
    result = run_page("~~~python\nprint('hi')\n~~~\n")
    assert any("no Output block" in f for f in result.failures)


def test_output_block_after_silent_block_fails(run_page) -> None:
    result = run_page(
        """
        ~~~python
        x = 1
        ~~~

        ~~~text title="Output"
        1
        ~~~
        """
    )
    assert any("prints nothing" in f for f in result.failures)


def test_orphan_output_after_norun_fails(run_page) -> None:
    result = run_page(
        """
        ~~~python norun
        print("network")
        ~~~

        ~~~text title="Output"
        network
        ~~~
        """
    )
    assert any("does not follow a block that runs" in f for f in result.failures)


def test_norun_block_is_not_executed(run_page) -> None:
    result = run_page("~~~python norun\nraise SystemExit('never')\n~~~\n")
    assert result.ok, result.failures
    assert result.blocks_run == 0


def test_raises_shows_last_traceback_line(run_page) -> None:
    result = run_page(
        """
        ~~~python raises=ValueError
        print("parsing")
        int("abc")
        ~~~

        ~~~text title="Output"
        parsing
        ValueError: invalid literal for int() with base 10: 'abc'
        ~~~
        """
    )
    assert result.ok, result.failures


def test_raises_custom_exception_defined_on_page(run_page) -> None:
    result = run_page(
        """
        ~~~python
        class DataError(Exception):
            pass
        ~~~

        ~~~python raises=DataError
        raise DataError("missing column: price")
        ~~~

        ~~~text title="Output"
        DataError: missing column: price
        ~~~
        """
    )
    assert result.ok, result.failures


def test_raises_without_exception_fails(run_page) -> None:
    result = run_page("~~~python raises=KeyError\nx = 1\n~~~\n")
    assert any("nothing was raised" in f for f in result.failures)


def test_unexpected_exception_fails(run_page) -> None:
    result = run_page("~~~python\n1 / 0\n~~~\n")
    assert any("ZeroDivisionError" in f for f in result.failures)


def test_warnings_fail(run_page) -> None:
    result = run_page(
        """
        ~~~python
        import warnings
        warnings.warn("old api", FutureWarning)
        ~~~
        """
    )
    assert any("stderr" in f for f in result.failures)


def test_stderr_flag_merges_logging_output(run_page) -> None:
    result = run_page(
        """
        ~~~python stderr
        import logging
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
        logging.info("loaded 3 rows")
        ~~~

        ~~~text title="Output"
        INFO loaded 3 rows
        ~~~
        """
    )
    assert result.ok, result.failures


def test_logging_handler_survives_across_blocks(run_page) -> None:
    result = run_page(
        """
        ~~~python
        import logging
        import sys
        logging.basicConfig(stream=sys.stdout, format="%(message)s", level="INFO")
        logging.info("first")
        ~~~

        ~~~text title="Output"
        first
        ~~~

        ~~~python
        logging.info("second")
        ~~~

        ~~~text title="Output"
        second
        ~~~
        """
    )
    assert result.ok, result.failures


def test_bare_expression_fails(run_page) -> None:
    result = run_page("~~~python\nx = [1, 2]\nx\n~~~\n")
    assert any("bare expression" in f for f in result.failures)


def test_data_dir_resolves(run_page, tmp_path: Path, monkeypatch) -> None:
    data = tmp_path / "public_data"
    data.mkdir()
    (data / "tiny.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    monkeypatch.setattr(verify_docs, "DATA_DIR", data)
    result = run_page(
        """
        ~~~python
        from pathlib import Path
        print(Path("data/tiny.csv").read_text().splitlines()[1])
        ~~~

        ~~~text title="Output"
        1,2
        ~~~
        """
    )
    assert result.ok, result.failures


def test_dataclass_and_pickle_work_in_namespace(run_page) -> None:
    result = run_page(
        """
        ~~~python
        import pickle
        from dataclasses import dataclass

        @dataclass
        class Reading:
            sensor: str
            value: float

        restored = pickle.loads(pickle.dumps(Reading("s1", 21.5)))
        print(restored)
        ~~~

        ~~~text title="Output"
        Reading(sensor='s1', value=21.5)
        ~~~
        """
    )
    assert result.ok, result.failures


def test_sections_get_fresh_namespace_after_setup(run_page) -> None:
    result = run_page(
        """
        ~~~python setup
        BASE = 10
        ~~~

        ### Ex 1

        ~~~python
        value = BASE + 1
        print(value)
        ~~~

        ~~~text title="Output"
        11
        ~~~

        ### Ex 2

        ~~~python raises=NameError
        print(value)
        ~~~

        ~~~text title="Output"
        NameError: name 'value' is not defined. Did you mean: 'False'?
        ~~~
        """,
        name="exercises.mdx",
    )
    assert result.ok, result.failures


def test_expected_output_must_match_solution(run_page) -> None:
    body = """
    ### Ex 1

    ~~~text title="Expected output"
    {expected}
    ~~~

    <details>
    <summary>Solution</summary>

    ~~~python
    result = sum([1, 2, 3])
    assert result == 6
    print(result)
    ~~~

    ~~~text title="Output"
    6
    ~~~

    </details>
    """
    assert run_page(body.replace("{expected}", "6"), name="exercises.mdx").ok
    bad = run_page(body.replace("{expected}", "7"), name="exercises.mdx")
    assert any("does not match the solution" in f for f in bad.failures)


def test_pycon_transcript_is_replayed(run_page) -> None:
    good = run_page(
        """
        ~~~pycon
        >>> 2 + 3
        5
        >>> name = "Ada"
        >>> name.upper()
        'ADA'
        >>> 1 / 0
        Traceback (most recent call last):
          File "<stdin>", line 1, in <module>
        ZeroDivisionError: division by zero
        ~~~
        """
    )
    assert good.ok, good.failures
    bad = run_page("~~~pycon\n>>> 2 + 3\n6\n~~~\n")
    assert any("REPL transcript differs" in f for f in bad.failures)


def test_figure_is_saved_and_must_be_shown(run_page, tmp_path: Path) -> None:
    code = """
    ~~~python
    import matplotlib.pyplot as plt
    plt.plot([1, 2, 3])
    plt.show()
    ~~~
    """
    missing = run_page(code)
    assert any("does not show it" in f for f in missing.failures)
    shown = run_page(
        code + '\n<Figure src="generated/_external/lesson/fig-01.png" alt="line" />\n'
    )
    assert shown.ok, shown.failures
    assert (tmp_path / "generated" / "_external" / "lesson" / "fig-01.png").is_file()


def test_shell_run_block_and_timing_mask(run_page) -> None:
    result = run_page(
        """
        ~~~bash run
        echo "done in 0.42s"
        ~~~

        ~~~text title="Output"
        done in 0.01s
        ~~~
        """
    )
    assert result.ok, result.failures


def test_file_block_must_match_snippet(
    run_page, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    snippets = tmp_path / "snippets"
    (snippets / "demo").mkdir(parents=True)
    script = snippets / "demo" / "hello.py"
    script.write_text('import sys\n\nprint("hi", sys.argv[1])\n', encoding="utf-8")
    monkeypatch.setattr(verify_docs, "SNIPPETS_DIR", snippets)
    monkeypatch.setattr(verify_docs, "REPO_ROOT", tmp_path)
    good = run_page(
        """
        ~~~python file=snippets/demo/hello.py args="Ada"
        import sys

        print("hi", sys.argv[1])
        ~~~

        ~~~text title="Output"
        hi Ada
        ~~~
        """
    )
    assert good.ok, good.failures
    bad = run_page(
        """
        ~~~python file=snippets/demo/hello.py args="Ada"
        print("something else")
        ~~~

        ~~~text title="Output"
        hi Ada
        ~~~
        """
    )
    assert any("differs from hello.py" in f for f in bad.failures)


def test_output_width_limit(run_page) -> None:
    long_line = "x" * 120
    result = run_page(
        f"""
        ~~~python
        print("{long_line}")
        ~~~

        ~~~text title="Output"
        {long_line}
        ~~~
        """
    )
    assert any("max 100" in f for f in result.failures)


def test_lint_reports_ruff_findings(run_page) -> None:
    result = run_page("~~~python\nimport os, sys\n~~~\n", lint=True)
    assert any("ruff E401" in f for f in result.failures)
    clean = run_page("~~~python nolint\nimport os, sys\n~~~\n", lint=True)
    assert clean.ok, clean.failures


def test_main_exit_code_and_summary(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(verify_docs, "GENERATED_DIR", tmp_path / "generated")
    page = tmp_path / "lesson.mdx"
    page.write_text(
        mdx('~~~python\nprint("ok")\n~~~\n\n~~~text title="Output"\nok\n~~~\n')
    )
    assert verify_docs.main(["--page", str(page), "--no-lint"]) == 0
    assert "0 failures" in capsys.readouterr().out
    page.write_text(
        mdx('~~~python\nprint("ok")\n~~~\n\n~~~text title="Output"\nno\n~~~\n')
    )
    assert verify_docs.main(["--page", str(page), "--no-lint"]) == 1


def test_name_error_keeps_did_you_mean_hint(run_page) -> None:
    result = run_page(
        """
        ~~~python
        revenue = 120
        ~~~

        ~~~python raises=NameError
        print(revenu)
        ~~~

        ~~~text title="Output"
        NameError: name 'revenu' is not defined. Did you mean: 'revenue'?
        ~~~
        """
    )
    assert result.ok, result.failures


def test_project_expected_output_matches_later_solution(run_page) -> None:
    result = run_page(
        """
        ## Requirements

        ~~~text title="Expected output"
        total: 6
        ~~~

        ## Reference solution

        <details>
        <summary>Reference solution</summary>

        ~~~python
        print("total:", sum([1, 2, 3]))
        ~~~

        ~~~text title="Output"
        total: 6
        ~~~

        </details>
        """,
        name="project.mdx",
    )
    assert result.ok, result.failures


def test_syntax_error_can_be_taught_with_raises(run_page) -> None:
    result = run_page(
        """
        ~~~python raises=IndentationError
        for reading in [20.5, 21.0]:
        print(reading)
        ~~~

        ~~~text title="Output"
        IndentationError: expected an indented block after 'for' statement on line 1
        ~~~
        """,
        lint=True,
    )
    assert result.ok, result.failures


def test_inline_blocks_see_script_like_argv(run_page) -> None:
    result = run_page(
        """
        ~~~python
        import sys

        print(sys.argv)
        ~~~

        ~~~text title="Output"
        ['main.py']
        ~~~
        """
    )
    assert result.ok, result.failures


def test_file_traceback_with_stderr_and_masked_paths(
    run_page, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    snippets = tmp_path / "snippets"
    (snippets / "demo").mkdir(parents=True)
    (snippets / "demo" / "boom.py").write_text(
        'def load():\n    raise ValueError("bad row")\n\n\nload()\n', encoding="utf-8"
    )
    monkeypatch.setattr(verify_docs, "SNIPPETS_DIR", snippets)
    monkeypatch.setattr(verify_docs, "REPO_ROOT", tmp_path)
    result = run_page(
        """
        ~~~python file=snippets/demo/boom.py raises=ValueError stderr
        def load():
            raise ValueError("bad row")


        load()
        ~~~

        ~~~text title="Output"
        Traceback (most recent call last):
          File "/path/to/my-course/boom.py", line 5, in <module>
            load()
            ~~~~^^
          File "/path/to/my-course/boom.py", line 2, in load
            raise ValueError("bad row")
        ValueError: bad row
        ~~~
        """
    )
    assert result.ok, result.failures


def test_expected_output_masks_durations_of_shell_solution(run_page) -> None:
    result = run_page(
        """
        ### Ex 1

        ~~~text title="Expected output"
        3 passed in 0.01s
        ~~~

        <details>
        <summary>Solution</summary>

        ~~~bash run
        echo "3 passed in 0.52s"
        ~~~

        ~~~text title="Output"
        3 passed in 0.02s
        ~~~

        </details>
        """,
        name="exercises.mdx",
    )
    assert result.ok, result.failures


def test_long_exception_line_after_raises_is_allowed(run_page) -> None:
    message = "x" * 120
    result = run_page(
        f"""
        ~~~python raises=ValueError
        raise ValueError("{message}")
        ~~~

        ~~~text title="Output"
        ValueError: {message}
        ~~~
        """
    )
    assert result.ok, result.failures
