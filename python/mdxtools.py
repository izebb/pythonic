"""Shared MDX parsing helpers for verify_docs.py and audit_content.py.

The parser is line based. It finds fenced code blocks in document order
(including blocks inside JSX components and ``<details>``), Markdown
headings, ``<details>``/``<summary>`` nesting and the YAML frontmatter.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "src" / "content" / "docs"
PUBLIC_DIR = REPO_ROOT / "public"
CURRICULUM_FILE = REPO_ROOT / "src" / "data" / "curriculum.json"

PYTHON_LANGS = {"python", "py", "python3"}
SHELL_LANGS = {"bash", "sh", "shell", "zsh", "console"}
OUTPUT_TITLE = "Output"
EXPECTED_TITLE = "Expected output"

FENCE_RE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})[ \t]+(?P<text>.*?)[ \t]*#*[ \t]*$")
DETAILS_OPEN_RE = re.compile(r"<details\b[^>]*>", re.IGNORECASE)
DETAILS_CLOSE_RE = re.compile(r"</details\s*>", re.IGNORECASE)
SUMMARY_RE = re.compile(r"<summary\b[^>]*>(?P<label>.*?)</summary\s*>", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")


@dataclass
class Heading:
    """A Markdown heading outside code fences."""

    level: int
    text: str
    line: int


@dataclass
class CodeBlock:
    """A fenced code block and its context in the page."""

    index: int
    lang: str
    meta: str
    flags: dict[str, Any]
    content: str
    line: int
    end_line: int
    h2: str | None = None
    h3: str | None = None
    details: list[str] = field(default_factory=list)

    @property
    def title(self) -> str | None:
        """Return the ``title="..."`` meta value, if any."""
        value = self.flags.get("title")
        return value if isinstance(value, str) else None

    @property
    def is_python(self) -> bool:
        return self.lang in PYTHON_LANGS

    @property
    def is_output(self) -> bool:
        return self.lang == "text" and self.title == OUTPUT_TITLE

    @property
    def is_expected(self) -> bool:
        return self.lang == "text" and self.title == EXPECTED_TITLE

    @property
    def norun(self) -> bool:
        return bool(self.flags.get("norun"))

    @property
    def is_setup(self) -> bool:
        return bool(self.flags.get("setup"))

    @property
    def runs(self) -> bool:
        """True when the verifier executes this block."""
        if self.norun:
            return False
        if self.is_python or self.lang == "pycon":
            return True
        return self.lang in SHELL_LANGS and bool(self.flags.get("run"))

    @property
    def in_solution(self) -> bool:
        return any("solution" in label.lower() for label in self.details)


@dataclass
class Page:
    """A parsed MDX page."""

    path: Path
    text: str
    frontmatter: dict[str, Any]
    blocks: list[CodeBlock]
    headings: list[Heading]
    lines: list[str]
    #: line numbers (1-based) that are inside code fences
    code_lines: set[int]

    @property
    def rel(self) -> str:
        """Path relative to the docs directory, with forward slashes."""
        try:
            return self.path.resolve().relative_to(DOCS_DIR).as_posix()
        except ValueError:
            return "_external/" + self.path.name

    @property
    def slug(self) -> str:
        """Docs-relative path without the extension (``.../index`` kept)."""
        rel = self.rel
        return rel.rsplit(".", 1)[0]

    @property
    def kind(self) -> str:
        """``sections`` or ``page`` verification mode."""
        mode = self.frontmatter.get("verify")
        if mode in {"page", "sections"}:
            return str(mode)
        stem = self.path.stem
        return "sections" if stem in {"exercises", "checkpoint", "project"} else "page"

    def prose_lines(self) -> list[tuple[int, str]]:
        """Return (line number, text) pairs outside code fences."""
        return [
            (number, line)
            for number, line in enumerate(self.lines, start=1)
            if number not in self.code_lines
        ]


def tokenize_meta(meta: str) -> list[str]:
    """Split a fence meta string into tokens.

    Quotes, ``{...}`` ranges and ``/regex/`` markers stay in one token.
    """
    tokens: list[str] = []
    buf: list[str] = []
    i = 0
    closers = {'"': '"', "'": "'", "{": "}", "/": "/"}
    while i < len(meta):
        ch = meta[i]
        if ch.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
            i += 1
            continue
        if ch in closers and (not buf or buf[-1] == "="):
            closer = closers[ch]
            j = i + 1
            while j < len(meta):
                if meta[j] == "\\" and j + 1 < len(meta):
                    j += 2
                    continue
                if meta[j] == closer:
                    break
                j += 1
            buf.append(meta[i : j + 1])
            i = j + 1
            continue
        buf.append(ch)
        i += 1
    if buf:
        tokens.append("".join(buf))
    return tokens


def parse_meta(meta: str) -> dict[str, Any]:
    """Parse a fence meta string into a dict.

    ``key="value"`` and ``key=value`` give strings; bare words give ``True``.
    Expressive Code markers such as ``{1-3}`` or ``"text"`` are kept under
    the ``markers`` key.
    """
    flags: dict[str, Any] = {}
    markers: list[str] = []
    for token in tokenize_meta(meta):
        match = re.fullmatch(r"([A-Za-z_][\w-]*)=(.*)", token, re.DOTALL)
        if match:
            key, value = match.group(1), match.group(2)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            flags[key] = value
        elif re.fullmatch(r"[A-Za-z_][\w-]*", token):
            flags[token] = True
        else:
            markers.append(token)
    if markers:
        flags["markers"] = markers
    return flags


def split_frontmatter(text: str) -> tuple[dict[str, Any], int]:
    """Return (frontmatter dict, number of lines it uses)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, 0
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            raw = "\n".join(lines[1:end])
            data = yaml.safe_load(raw) or {}
            if not isinstance(data, dict):
                data = {}
            return data, end + 1
    return {}, 0


def parse_text(text: str, path: Path | None = None) -> Page:
    """Parse MDX text into a :class:`Page`."""
    frontmatter, fm_lines = split_frontmatter(text)
    lines = text.split("\n")
    blocks: list[CodeBlock] = []
    headings: list[Heading] = []
    code_lines: set[int] = set(range(1, fm_lines + 1))
    details_stack: list[str] = []
    h2: str | None = None
    h3: str | None = None
    i = fm_lines
    while i < len(lines):
        line = lines[i]
        number = i + 1
        fence = FENCE_RE.match(line)
        if fence:
            indent = len(fence.group("indent"))
            marker = fence.group("fence")
            info = fence.group("info").strip()
            lang, _, meta = info.partition(" ")
            body: list[str] = []
            j = i + 1
            closed = False
            while j < len(lines):
                candidate = lines[j]
                stripped = candidate.strip()
                if (
                    stripped.startswith(marker[0] * len(marker))
                    and set(stripped) == {marker[0]}
                    and len(stripped) >= len(marker)
                ):
                    closed = True
                    break
                body.append(_dedent(candidate, indent))
                j += 1
            end = j if closed else len(lines) - 1
            code_lines.update(range(number, end + 2))
            blocks.append(
                CodeBlock(
                    index=len(blocks),
                    lang=lang.strip().lower(),
                    meta=meta.strip(),
                    flags=parse_meta(meta.strip()),
                    content="\n".join(body),
                    line=number,
                    end_line=end + 1,
                    h2=h2,
                    h3=h3,
                    details=list(details_stack),
                )
            )
            i = end + 1
            continue
        heading = HEADING_RE.match(line)
        if heading and not line.startswith((" ", "\t")):
            level = len(heading.group("hashes"))
            text_value = heading.group("text").strip()
            headings.append(Heading(level=level, text=text_value, line=number))
            if level <= 2:
                h2, h3 = text_value, None
            elif level == 3:
                h3 = text_value
        _track_details(line, details_stack)
        i += 1
    return Page(
        path=path or Path("<memory>"),
        text=text,
        frontmatter=frontmatter,
        blocks=blocks,
        headings=headings,
        lines=lines,
        code_lines=code_lines,
    )


def _dedent(line: str, indent: int) -> str:
    """Remove up to ``indent`` leading whitespace characters."""
    count = 0
    while count < indent and count < len(line) and line[count] in " \t":
        count += 1
    return line[count:]


def _track_details(line: str, stack: list[str]) -> None:
    """Update the ``<details>`` stack with the tags found in ``line``."""
    events: list[tuple[int, str, str]] = []
    for match in DETAILS_OPEN_RE.finditer(line):
        events.append((match.start(), "open", ""))
    for match in DETAILS_CLOSE_RE.finditer(line):
        events.append((match.start(), "close", ""))
    for match in SUMMARY_RE.finditer(line):
        label = TAG_RE.sub("", match.group("label")).strip()
        events.append((match.start(), "summary", label))
    for _, kind, label in sorted(events):
        if kind == "open":
            stack.append("")
        elif kind == "close":
            if stack:
                stack.pop()
        elif stack:
            stack[-1] = label


def parse_file(path: Path) -> Page:
    """Read and parse an MDX file."""
    return parse_text(path.read_text(encoding="utf-8"), path)


def iter_doc_pages(root: Path = DOCS_DIR) -> list[Path]:
    """Return all ``.md``/``.mdx`` pages under ``root``, sorted."""
    return sorted(p for p in root.rglob("*") if p.suffix in {".md", ".mdx"})


def load_curriculum(path: Path = CURRICULUM_FILE) -> dict[str, Any]:
    """Load the curriculum definition shared with the Astro sidebar."""
    return json.loads(path.read_text(encoding="utf-8"))


def module_dirs(curriculum: dict[str, Any] | None = None) -> dict[int, Path]:
    """Map module number → its folder under the docs directory."""
    curriculum = curriculum or load_curriculum()
    result: dict[int, Path] = {}
    for part in curriculum["parts"]:
        for module in part["modules"]:
            result[module["number"]] = DOCS_DIR / part["dir"] / module["slug"]
    return result


def normalize_output(text: str) -> str:
    """Strip trailing whitespace on each line and trailing blank lines."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)
