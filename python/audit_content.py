"""Audit course content for completeness against the course templates.

It fails when a module lacks one of its 4 pages, has too few worked
examples, exercises (per tier) or self-check questions, has an exercise
without a hint, an expected output or a solution, or contains "TODO"
(outside ``norun`` blocks), "lorem", "coming soon" or an empty section.
It also checks each Part's checkpoint, each capstone, the cheat sheet
pages, the start-here pages, the home page and the glossary.

Usage::

    python python/audit_content.py               # everything
    python python/audit_content.py --module 01   # one module (+ nothing else)
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mdxtools import (  # noqa: E402
    DOCS_DIR,
    CodeBlock,
    Page,
    iter_doc_pages,
    load_curriculum,
    parse_file,
)

WARMUP_MIN = 8
CORE_MIN = 12
CHALLENGE_MIN = 5
EXAMPLES_MIN = 5
SELF_CHECK_MIN = 8
CHECKPOINT_MIN = 10

LESSON_SECTIONS = [
    "What you will learn",
    "Prerequisites",
    "Concepts",
    "Worked examples",
    "Pitfalls",
    "Where this is used beyond data science",
    "Summary",
    "Self-check questions",
    "Track your progress",
    "Next steps",
]
PROJECT_SECTIONS = [
    "Brief",
    "Dataset",
    "Requirements",
    "Step plan",
    "Rubric",
    "Stretch goals",
    "Reference solution",
]
CAPSTONE_SECTIONS = [
    "Brief",
    "Dataset",
    "Milestones",
    "Grading rubric",
    "Reference solution",
]
TIERS = {"Warm-up": "W", "Core": "C", "Challenge": "X"}
EXERCISE_ID_RE = re.compile(r"^M(\d{2})-([WCX])(\d{2}) · \S")
CHECKPOINT_ID_RE = re.compile(r"^P(\d)-(\d{2}) · \S")
BADGE_RE = re.compile(r"<Badge\b[^>]*\btext=\"(?P<text>[^\"]+)\"")
BANNED = [
    (re.compile(r"lorem", re.IGNORECASE), "lorem"),
    (re.compile(r"coming soon", re.IGNORECASE), "coming soon"),
    (re.compile(r"\bTBD\b"), "TBD"),
    (re.compile(r"\bFIXME\b"), "FIXME"),
]
TODO_RE = re.compile(r"\bTODO\b")
START_HERE = [
    "install-python",
    "environments",
    "editor",
    "running-code",
    "get-the-data",
    "how-to-study",
]


@dataclass
class Report:
    """Collected failures and the per-module counts table."""

    failures: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)

    def fail(self, where: str, message: str) -> None:
        self.failures.append(f"{where}: {message}")


# ---------------------------------------------------------------------------
# generic helpers
# ---------------------------------------------------------------------------
def section_lines(page: Page, heading_text: str, level: int = 2) -> list[str]:
    """Return the prose and code lines under one heading."""
    start = None
    for heading in page.headings:
        if start is None and heading.level == level and heading.text == heading_text:
            start = heading.line
            continue
        if start is not None and heading.level <= level:
            return page.lines[start : heading.line - 1]
    return page.lines[start:] if start is not None else []


def h2_names(page: Page) -> list[str]:
    return [h.text for h in page.headings if h.level == 2]


def check_frontmatter(page: Page, report: Report, need_order: bool = False) -> None:
    for key in ("title", "description"):
        if not page.frontmatter.get(key):
            report.fail(page.rel, f"frontmatter lacks {key}")
    if need_order:
        sidebar = page.frontmatter.get("sidebar") or {}
        if not isinstance(sidebar, dict) or "order" not in sidebar:
            report.fail(page.rel, "frontmatter lacks sidebar.order")


def check_text_rules(page: Page, report: Report) -> None:
    """Banned words and TODO outside ``norun`` blocks."""
    norun_lines: set[int] = set()
    for block in page.blocks:
        if block.norun:
            norun_lines.update(range(block.line, block.end_line + 1))
    for number, line in enumerate(page.lines, start=1):
        for pattern, word in BANNED:
            if pattern.search(line):
                report.fail(page.rel, f"line {number} contains '{word}'")
        if TODO_RE.search(line) and number not in norun_lines:
            report.fail(
                page.rel, f"line {number} contains 'TODO' outside a norun block"
            )


def check_empty_sections(page: Page, report: Report) -> None:
    """A heading with no content before the next heading of the same level."""
    headings = page.headings
    for idx, heading in enumerate(headings):
        end = len(page.lines)
        nxt = headings[idx + 1] if idx + 1 < len(headings) else None
        if nxt is not None:
            end = nxt.line - 1
        body = [line for line in page.lines[heading.line : end] if line.strip()]
        if body:
            continue
        if nxt is not None and nxt.level > heading.level:
            continue
        report.fail(page.rel, f"empty section '{heading.text}' (line {heading.line})")


TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def table_cells(line: str) -> int:
    """Count GFM table cells. An unescaped ``|`` splits a cell, even in code."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    count, i = 1, 0
    while i < len(body):
        if body[i] == "\\":
            i += 2
            continue
        if body[i] == "|":
            count += 1
        i += 1
    return count


def check_tables(page: Page, report: Report) -> None:
    """Every row of a Markdown table has as many cells as its header."""
    prose = dict(page.prose_lines())
    numbers = sorted(prose)
    for idx, number in enumerate(numbers):
        line = prose[number]
        if not TABLE_SEP_RE.match(line) or idx == 0:
            continue
        header_no = numbers[idx - 1]
        if header_no != number - 1 or "|" not in prose[header_no]:
            continue
        expected = table_cells(prose[header_no])
        row = number + 1
        while row in prose and prose[row].strip().startswith("|"):
            got = table_cells(prose[row])
            if got != expected:
                report.fail(
                    page.rel,
                    f"table row at line {row} has {got} cells, header has {expected} "
                    "(escape | inside code as \\|)",
                )
            row += 1


def check_common(page: Page, report: Report, need_order: bool = False) -> None:
    check_frontmatter(page, report, need_order)
    check_text_rules(page, report)
    check_empty_sections(page, report)
    check_tables(page, report)


def has_lookup_and_gotchas(page: Page, report: Report) -> None:
    if not any("|" in line and "i want to" in line.lower() for line in page.lines):
        report.fail(page.rel, "no 'I want to… | Use…' lookup table")
    if "Gotchas" not in h2_names(page):
        report.fail(page.rel, "no '## Gotchas' section")


# ---------------------------------------------------------------------------
# exercises (exercise, checkpoint and project pages)
# ---------------------------------------------------------------------------
@dataclass
class Exercise:
    """One H3 exercise section."""

    title: str
    line: int
    lines: list[str]
    blocks: list[CodeBlock]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def badges(self) -> list[str]:
        return BADGE_RE.findall(self.text)

    def hints(self) -> int:
        return len(re.findall(r"<summary>[^<]*Hint", self.text, re.IGNORECASE))

    def has_expected(self) -> bool:
        return any(b.is_expected for b in self.blocks) or (
            "**Acceptance criteria" in self.text
        )

    def solution_blocks(self) -> list[CodeBlock]:
        return [b for b in self.blocks if b.in_solution and b.runs]

    def has_starter(self) -> bool:
        return any(
            b.norun and b.is_python and not b.in_solution and not b.details
            for b in self.blocks
        )


def exercises_in(page: Page) -> list[Exercise]:
    found: list[Exercise] = []
    headings = page.headings
    for idx, heading in enumerate(headings):
        if heading.level != 3:
            continue
        end = len(page.lines)
        for later in headings[idx + 1 :]:
            if later.level <= 3:
                end = later.line - 1
                break
        blocks = [b for b in page.blocks if heading.line < b.line <= end]
        found.append(
            Exercise(
                title=heading.text,
                line=heading.line,
                lines=page.lines[heading.line : end],
                blocks=blocks,
            )
        )
    return found


def check_exercise(page: Page, ex: Exercise, report: Report) -> str | None:
    """Check one exercise. Return its tier name (or None)."""
    where = f"{page.rel} '{ex.title}'"
    tiers = [b for b in ex.badges() if b in TIERS]
    tier = tiers[0] if tiers else None
    if tier is None:
        report.fail(where, "no tier <Badge> (Warm-up, Core or Challenge)")
    if ex.hints() < 1:
        report.fail(where, "no hint (<details><summary>Hint 1</summary>)")
    if ex.hints() > 3:
        report.fail(where, "more than 3 hints")
    if not ex.has_expected():
        report.fail(where, "no 'Expected output' block or **Acceptance criteria**")
    solution = ex.solution_blocks()
    if not solution:
        report.fail(where, "no runnable solution inside <details><summary>Solution")
    elif not any("assert" in b.content for b in solution if b.is_python):
        report.fail(where, "solution code has no assert checks")
    if not ex.has_starter():
        report.fail(where, "no starter code block marked norun")
    return tier


def check_exercises_page(page: Page, module: int, report: Report) -> dict[str, int]:
    counts = {"W": 0, "C": 0, "X": 0}
    for ex in exercises_in(page):
        match = EXERCISE_ID_RE.match(ex.title)
        if not match:
            report.fail(
                page.rel, f"exercise heading '{ex.title}' is not 'MNN-W01 · Name'"
            )
        elif int(match.group(1)) != module:
            report.fail(page.rel, f"exercise '{ex.title}' has the wrong module number")
        tier = check_exercise(page, ex, report)
        if tier:
            letter = TIERS[tier]
            counts[letter] += 1
            if match and match.group(2) != letter:
                report.fail(
                    page.rel, f"exercise '{ex.title}' id letter does not match {tier}"
                )
    for letter, minimum, name in (
        ("W", WARMUP_MIN, "warm-up"),
        ("C", CORE_MIN, "core"),
        ("X", CHALLENGE_MIN, "challenge"),
    ):
        if counts[letter] < minimum:
            report.fail(page.rel, f"{counts[letter]} {name} exercises (need {minimum})")
    return counts


# ---------------------------------------------------------------------------
# module pages
# ---------------------------------------------------------------------------
def check_lesson(page: Page, report: Report) -> tuple[int, int]:
    check_common(page, report, need_order=True)
    names = h2_names(page)
    for section in LESSON_SECTIONS:
        if section not in names:
            report.fail(page.rel, f"lesson lacks '## {section}'")
    order = [names.index(s) for s in LESSON_SECTIONS if s in names]
    if order != sorted(order):
        report.fail(page.rel, "lesson sections are not in template order")
    # worked examples: H3s under '## Worked examples'
    examples = 0
    in_examples = False
    example_spans: list[tuple[str, int, int]] = []
    headings = page.headings
    for idx, heading in enumerate(headings):
        if heading.level == 2:
            in_examples = heading.text == "Worked examples"
            continue
        if in_examples and heading.level == 3:
            examples += 1
            end = len(page.lines)
            for later in headings[idx + 1 :]:
                if later.level <= 3:
                    end = later.line - 1
                    break
            example_spans.append((heading.text, heading.line, end))
    if examples < EXAMPLES_MIN:
        report.fail(page.rel, f"{examples} worked examples (need {EXAMPLES_MIN})")
    for title, start, end in example_spans:
        body = "\n".join(page.lines[start:end])
        where = f"{page.rel} example '{title}'"
        if "**Goal:**" not in body:
            report.fail(where, "no **Goal:** line")
        steps = re.findall(r"^#### Step \d+ — \S", body, re.MULTILINE)
        if not steps:
            report.fail(where, "no '#### Step N — ...' headings")
        if "Common mistakes" not in body:
            report.fail(where, "no 'Common mistakes' part")
        runs = [b for b in page.blocks if start < b.line <= end and b.runs]
        if not runs:
            report.fail(where, "no runnable code")
    self_check = "\n".join(section_lines(page, "Self-check questions"))
    questions = len(re.findall(r"<details\b", self_check))
    if questions < SELF_CHECK_MIN:
        report.fail(
            page.rel, f"{questions} self-check questions (need {SELF_CHECK_MIN})"
        )
    if "<ModuleProgress" not in page.text:
        report.fail(page.rel, "no <ModuleProgress> component")
    pitfalls = "\n".join(section_lines(page, "Pitfalls"))
    if "|" not in pitfalls:
        report.fail(page.rel, "Pitfalls section has no table")
    next_steps = "\n".join(section_lines(page, "Next steps"))
    for target in ("exercises/", "project/", "cheatsheet/"):
        if target not in next_steps:
            report.fail(page.rel, f"Next steps does not link to {target}")
    return examples, questions


def check_project(page: Page, report: Report, sections: list[str]) -> None:
    check_common(page, report, need_order=True)
    names = h2_names(page)
    for section in sections:
        if section not in names:
            report.fail(page.rel, f"lacks '## {section}'")
    solution = section_lines(page, "Reference solution")
    start_line = next(
        (
            h.line
            for h in page.headings
            if h.text == "Reference solution" and h.level == 2
        ),
        None,
    )
    if start_line is not None:
        end_line = start_line + len(solution)
        blocks = [
            b for b in page.blocks if start_line < b.line <= end_line and b.in_solution
        ]
        if "<details" not in "\n".join(solution):
            report.fail(page.rel, "reference solution is not in a <details> block")
        if not any(b.runs for b in blocks):
            report.fail(page.rel, "reference solution has no runnable code")


def check_module(part_dir: str, module: dict, report: Report) -> None:
    number = module["number"]
    folder = DOCS_DIR / part_dir / module["slug"]
    pages = {
        name: folder / f"{name}.mdx"
        for name in ("index", "exercises", "project", "cheatsheet")
    }
    present = {name: path.is_file() for name, path in pages.items()}
    for name, ok in present.items():
        if not ok:
            report.fail(
                f"module {number:02d}",
                f"missing {part_dir}/{module['slug']}/{name}.mdx",
            )
    examples = questions = 0
    counts = {"W": 0, "C": 0, "X": 0}
    if present["index"]:
        examples, questions = check_lesson(parse_file(pages["index"]), report)
    if present["exercises"]:
        page = parse_file(pages["exercises"])
        check_common(page, report, need_order=True)
        counts = check_exercises_page(page, number, report)
    if present["project"]:
        check_project(parse_file(pages["project"]), report, PROJECT_SECTIONS)
    if present["cheatsheet"]:
        page = parse_file(pages["cheatsheet"])
        check_common(page, report, need_order=True)
        has_lookup_and_gotchas(page, report)
    marks = "".join(
        "✓" if present[n] else "✗"
        for n in ("index", "exercises", "project", "cheatsheet")
    )
    report.rows.append(
        [
            f"{number:02d}",
            module["title"][:34],
            marks,
            str(examples),
            str(counts["W"]),
            str(counts["C"]),
            str(counts["X"]),
            str(questions),
        ]
    )


# ---------------------------------------------------------------------------
# other pages
# ---------------------------------------------------------------------------
def check_checkpoint(part: dict, report: Report) -> None:
    path = DOCS_DIR / part["dir"] / "checkpoint.mdx"
    where = f"part {part['number']} checkpoint"
    if not path.is_file():
        report.fail(where, f"missing {part['dir']}/checkpoint.mdx")
        return
    page = parse_file(path)
    check_common(page, report, need_order=True)
    exercises = exercises_in(page)
    for ex in exercises:
        if not CHECKPOINT_ID_RE.match(ex.title):
            report.fail(
                page.rel, f"checkpoint heading '{ex.title}' is not 'PN-01 · Name'"
            )
        check_exercise(page, ex, report)
    if len(exercises) < CHECKPOINT_MIN:
        report.fail(page.rel, f"{len(exercises)} exercises (need {CHECKPOINT_MIN})")
    rubric = "\n".join(section_lines(page, "Self-assessment rubric"))
    if not rubric or "ready" not in rubric.lower():
        report.fail(
            page.rel, "no '## Self-assessment rubric' with 'you are ready when…'"
        )
    report.rows.append(
        [
            f"P{part['number']}",
            "Checkpoint",
            "✓",
            "-",
            "-",
            "-",
            "-",
            f"{len(exercises)} ex",
        ]
    )


def check_capstones(curriculum: dict, report: Report) -> None:
    caps = curriculum["capstones"]
    index = DOCS_DIR / caps["dir"] / "index.mdx"
    if not index.is_file():
        report.fail("capstones", "missing capstones/index.mdx")
    else:
        check_common(parse_file(index), report)
    for item in caps["items"]:
        path = DOCS_DIR / caps["dir"] / f"{item['slug']}.mdx"
        if not path.is_file():
            report.fail("capstones", f"missing capstones/{item['slug']}.mdx")
            continue
        check_project(parse_file(path), report, CAPSTONE_SECTIONS)
        report.rows.append(
            [f"C{item['number']}", item["title"][:34], "✓", "-", "-", "-", "-", "-"]
        )


def check_site_pages(report: Report) -> None:
    home = DOCS_DIR / "index.mdx"
    if not home.is_file():
        report.fail("home", "missing index.mdx")
    else:
        page = parse_file(home)
        check_common(page, report)
        for path_name in ("Python developer", "Data analyst", "ML engineer"):
            if path_name not in page.text:
                report.fail(
                    page.rel, f"home page lacks the '{path_name}' learning path"
                )
    for name in START_HERE:
        path = DOCS_DIR / "start-here" / f"{name}.mdx"
        if not path.is_file():
            report.fail("start-here", f"missing start-here/{name}.mdx")
        else:
            check_common(parse_file(path), report)
    glossary = DOCS_DIR / "glossary.mdx"
    if not glossary.is_file():
        report.fail("glossary", "missing glossary.mdx")
    else:
        check_common(parse_file(glossary), report)
    cheat_dir = DOCS_DIR / "cheatsheet"
    pages = iter_doc_pages(cheat_dir) if cheat_dir.is_dir() else []
    if not pages:
        report.fail("cheatsheet", "missing master cheat sheet pages")
    for path in pages:
        page = parse_file(path)
        check_common(page, report)
        if path.stem not in {"printable"}:
            has_lookup_and_gotchas(page, report)


def print_table(rows: list[list[str]]) -> None:
    header = [
        "Mod",
        "Title",
        "Pages",
        "Examples",
        "Warm-up",
        "Core",
        "Challenge",
        "Self-check",
    ]
    widths = [max(len(r[i]) for r in [header, *rows]) for i in range(len(header))]
    line = "  ".join(h.ljust(w) for h, w in zip(header, widths, strict=True))
    print(line)
    print("-" * len(line))
    for row in rows:
        print("  ".join(c.ljust(w) for c, w in zip(row, widths, strict=True)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--module", action="append", help="only these modules")
    parser.add_argument("-q", "--quiet", action="store_true", help="no table")
    args = parser.parse_args(argv)
    curriculum = load_curriculum()
    report = Report()
    wanted = {int(m) for m in args.module} if args.module else None
    for part in curriculum["parts"]:
        for module in part["modules"]:
            if wanted is None or module["number"] in wanted:
                check_module(part["dir"], module, report)
        if wanted is None:
            check_checkpoint(part, report)
    if wanted is None:
        check_capstones(curriculum, report)
        check_site_pages(report)
    if not args.quiet:
        print_table(report.rows)
        print()
    for failure in report.failures:
        print(f"FAIL  {failure}")
    print(
        f"\nSummary: {len(report.rows)} items audited, {len(report.failures)} failures"
    )
    return 1 if report.failures else 0


if __name__ == "__main__":
    sys.exit(main())
