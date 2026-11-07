"""Tests for the content audit."""

from __future__ import annotations

from pathlib import Path

import pytest

import audit_content
import mdxtools

F = "```"


def front(title: str) -> str:
    return (
        f"---\ntitle: {title}\ndescription: {title} page\nsidebar:\n  order: 1\n---\n\n"
    )


def lesson(examples: int = 5, questions: int = 8) -> str:
    parts = [front("Lesson"), "## What you will learn\n\n- Variables\n"]
    parts.append("## Prerequisites\n\n- None\n")
    parts.append("## Concepts\n\nA variable is a name for a value.\n")
    parts.append("## Worked examples\n\nRun each step.\n")
    for n in range(1, examples + 1):
        parts.append(
            f"### Example {n} — Totals\n\n**Goal:** add numbers.\n\n"
            f"#### Step 1 — Add\n\n{F}python\nprint({n} + 1)\n{F}\n\n"
            f'{F}text title="Output"\n{n + 1}\n{F}\n\nIt adds.\n\n'
            "**Common mistakes:** none.\n"
        )
    parts.append(
        "## Pitfalls\n\n| Mistake | Symptom | Fix |\n|---|---|---|\n| a | b | c |\n"
    )
    parts.append("## Where this is used beyond data science\n\n- Web apps\n")
    parts.append("## Summary\n\n- Names point to values.\n")
    parts.append("## Self-check questions\n\n")
    for n in range(1, questions + 1):
        parts.append(
            f"**Q{n}.** Why?\n\n<details>\n<summary>Answer</summary>\n\n"
            "Because.\n\n</details>\n"
        )
    parts.append('## Track your progress\n\n<ModuleProgress id="m01" />\n')
    parts.append(
        "## Next steps\n\n- [Exercises](/p/m/exercises/)\n- [Project](/p/m/project/)\n"
        "- [Cheat sheet](/p/m/cheatsheet/)\n"
    )
    return "\n".join(parts)


def exercise(module: int, letter: str, n: int, tier: str, hint: bool = True) -> str:
    hint_block = (
        "<details>\n<summary>Hint 1</summary>\n\nUse +.\n\n</details>\n" if hint else ""
    )
    return (
        f'### M{module:02d}-{letter}{n:02d} · Add\n\n<Badge text="{tier}" />\n\n'
        f"Add numbers.\n\n{F}python norun\n# TODO: add\n{F}\n\n"
        f'{F}text title="Expected output"\n3\n{F}\n\n{hint_block}\n'
        f"<details>\n<summary>Solution</summary>\n\n"
        f"{F}python\nx = 1 + 2\nassert x == 3\n"
        f'print(x)\n{F}\n\n{F}text title="Output"\n3\n{F}\n\n</details>\n'
    )


def exercises_page(
    module: int = 1, w: int = 8, c: int = 12, x: int = 5, hint: bool = True
) -> str:
    parts = [front("Exercises"), "## Warm-up\n"]
    parts += [exercise(module, "W", n, "Warm-up", hint) for n in range(1, w + 1)]
    parts.append("## Core\n")
    parts += [exercise(module, "C", n, "Core") for n in range(1, c + 1)]
    parts.append("## Challenge\n")
    parts += [exercise(module, "X", n, "Challenge") for n in range(1, x + 1)]
    return "\n".join(parts)


def project_page() -> str:
    sections = [
        "Brief",
        "Dataset",
        "Requirements",
        "Step plan",
        "Rubric",
        "Stretch goals",
    ]
    body = "".join(f"## {s}\n\nText for {s}.\n\n" for s in sections)
    body += (
        "## Reference solution\n\n<details>\n<summary>Reference solution</summary>\n\n"
        f'{F}python\nprint("ok")\n{F}\n\n'
        f'{F}text title="Output"\nok\n{F}\n\n</details>\n'
    )
    return front("Project") + body


def cheatsheet_page() -> str:
    return front("Cheat sheet") + (
        "## Quick lookup\n\n| I want to… | Use… |\n|---|---|\n| add | `+` |\n\n"
        "## Gotchas\n\n- `0.1 + 0.2` is not `0.3`.\n"
    )


@pytest.fixture
def docs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "docs"
    monkeypatch.setattr(audit_content, "DOCS_DIR", root)
    monkeypatch.setattr(mdxtools, "DOCS_DIR", root)
    return root


def write_module(docs: Path, **overrides: str) -> Path:
    folder = docs / "python-foundations" / "01-python-basics"
    folder.mkdir(parents=True, exist_ok=True)
    pages = {
        "index": lesson(),
        "exercises": exercises_page(),
        "project": project_page(),
        "cheatsheet": cheatsheet_page(),
    }
    pages.update(overrides)
    for name, text in pages.items():
        if text:
            (folder / f"{name}.mdx").write_text(text, encoding="utf-8")
    return folder


MODULE = {"number": 1, "slug": "01-python-basics", "title": "Python basics"}


def audit(docs: Path) -> audit_content.Report:
    report = audit_content.Report()
    audit_content.check_module("python-foundations", MODULE, report)
    return report


def test_complete_module_passes(docs: Path) -> None:
    write_module(docs)
    report = audit(docs)
    assert report.failures == []
    assert report.rows[0][3:] == ["5", "8", "12", "5", "8"]


def test_missing_page_fails(docs: Path) -> None:
    write_module(docs, project="")
    assert any("missing" in f and "project.mdx" in f for f in audit(docs).failures)


def test_too_few_examples_and_questions(docs: Path) -> None:
    write_module(docs, index=lesson(examples=4, questions=7))
    failures = audit(docs).failures
    assert any("4 worked examples" in f for f in failures)
    assert any("7 self-check questions" in f for f in failures)


def test_too_few_exercises_per_tier(docs: Path) -> None:
    write_module(docs, exercises=exercises_page(w=7, c=12, x=4))
    failures = audit(docs).failures
    assert any("7 warm-up" in f for f in failures)
    assert any("4 challenge" in f for f in failures)


def test_exercise_without_hint_fails(docs: Path) -> None:
    write_module(docs, exercises=exercises_page(hint=False))
    assert any("no hint" in f for f in audit(docs).failures)


def test_exercise_without_solution_or_expected_fails(docs: Path) -> None:
    text = exercises_page().replace(
        'title="Expected output"', 'title="Starter data"', 1
    )
    text = text.replace("<summary>Solution</summary>", "<summary>Notes</summary>", 1)
    write_module(docs, exercises=text)
    failures = audit(docs).failures
    assert any("no 'Expected output'" in f for f in failures)
    assert any("no runnable solution" in f for f in failures)


def test_todo_outside_norun_and_banned_words(docs: Path) -> None:
    text = lesson().replace(
        "A variable is a name", "TODO explain. Lorem ipsum. Coming soon"
    )
    write_module(docs, index=text)
    failures = audit(docs).failures
    assert any("'TODO' outside a norun block" in f for f in failures)
    assert any("'lorem'" in f for f in failures)
    assert any("'coming soon'" in f for f in failures)


def test_todo_inside_norun_starter_is_allowed(docs: Path) -> None:
    write_module(docs)
    assert not any("TODO" in f for f in audit(docs).failures)


def test_empty_section_fails(docs: Path) -> None:
    text = lesson().replace("## Summary\n\n- Names point to values.\n", "## Summary\n")
    write_module(docs, index=text)
    assert any("empty section 'Summary'" in f for f in audit(docs).failures)


def test_cheatsheet_needs_lookup_and_gotchas(docs: Path) -> None:
    write_module(docs, cheatsheet=front("CS") + "## Syntax\n\nSome text.\n")
    failures = audit(docs).failures
    assert any("lookup table" in f for f in failures)
    assert any("Gotchas" in f for f in failures)


def test_example_needs_goal_steps_and_mistakes(docs: Path) -> None:
    text = lesson().replace("**Goal:** add numbers.", "Add numbers.", 1)
    write_module(docs, index=text)
    assert any("no **Goal:** line" in f for f in audit(docs).failures)


def test_table_with_unescaped_pipe_in_code_fails(docs: Path) -> None:
    sheet = cheatsheet_page().replace(
        "| add | `+` |", "| add | `+` |\n| union | `a | b` |"
    )
    write_module(docs, cheatsheet=sheet)
    assert any("table row" in f for f in audit(docs).failures)
    escaped = cheatsheet_page().replace(
        "| add | `+` |", "| add | `+` |\n| union | `a \\| b` |"
    )
    write_module(docs, cheatsheet=escaped)
    assert not any("table row" in f for f in audit(docs).failures)
