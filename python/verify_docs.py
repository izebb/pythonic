"""Run every code block in the course and check its shown output.

Rules (see README.md, section "Verifier"):

* ``python`` blocks of a page run in document order in one fresh namespace,
  in a subprocess whose working directory has ``data/`` (a copy of
  ``public/data/``). ``MPLBACKEND=Agg`` is set.
* A block's stdout must equal the next ``text title="Output"`` block (after
  stripping trailing whitespace). A block that prints nothing has no
  output block.
* Meta flags: ``norun``, ``raises=Name``, ``setup``, ``file=path``,
  ``args="..."``, ``stderr``, ``timing``, ``nolint``; shell blocks with
  ``run`` are executed with bash; ``pycon`` blocks replay a REPL session.
* On exercise, checkpoint and project pages each H2/H3 section runs in a
  fresh namespace after the page's ``setup`` blocks.
* ``plt.show()`` saves ``public/generated/<page-slug>/fig-NN.png`` and
  Plotly's ``fig.show()`` writes ``plotly-NN.html``; every generated file
  must be referenced by the page.
* Every ``text title="Expected output"`` block must equal its solution's
  real output.

Usage::

    python python/verify_docs.py                 # every page
    python python/verify_docs.py --module 01     # one module
    python python/verify_docs.py --page src/content/docs/x.mdx
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mdxtools import (  # noqa: E402
    DOCS_DIR,
    PUBLIC_DIR,
    REPO_ROOT,
    CodeBlock,
    Page,
    iter_doc_pages,
    module_dirs,
    normalize_output,
    parse_file,
)

RUNNER = Path(__file__).resolve().parent / "verify_runner.py"
DATA_DIR = PUBLIC_DIR / "data"
GENERATED_DIR = PUBLIC_DIR / "generated"
SNIPPETS_DIR = REPO_ROOT / "python" / "snippets"
CACHE_FILE = REPO_ROOT / ".verify-cache.json"
MAX_OUTPUT_WIDTH = 100
TIMING_RE = re.compile(
    r"\d+(?:\.\d+)?(?:e[-+]?\d+)?\s?(?:ns|µs|us|ms|s|sec|secs|seconds)\b"
)
LINT_SELECT = "E4,E7,E9,E501,F,W,B,UP"
LINT_IGNORE = "F821,F401,E402,F811,F841,B905"
SYNTAX_ERRORS = {"SyntaxError", "IndentationError", "TabError"}
GENERATED_REF_RE = re.compile(r"generated/([\w./-]+?\.(?:png|html))")


@dataclass
class PageResult:
    """Outcome of verifying one page."""

    rel: str
    failures: list[str] = field(default_factory=list)
    blocks_run: int = 0
    seconds: float = 0.0
    cached: bool = False

    @property
    def ok(self) -> bool:
        return not self.failures


# ---------------------------------------------------------------------------
# static checks
# ---------------------------------------------------------------------------
def loc(block: CodeBlock) -> str:
    return f"line {block.line} [{block.lang}{' ' + block.meta if block.meta else ''}]"


def next_block(page: Page, block: CodeBlock) -> CodeBlock | None:
    nxt = block.index + 1
    return page.blocks[nxt] if nxt < len(page.blocks) else None


def output_for(page: Page, block: CodeBlock) -> CodeBlock | None:
    nxt = next_block(page, block)
    return nxt if nxt is not None and nxt.is_output else None


def snippet_path(block: CodeBlock) -> Path | None:
    value = block.flags.get("file")
    return REPO_ROOT / value if isinstance(value, str) else None


def snippet_group(path: Path) -> Path:
    """Return ``python/snippets/<group>`` for a snippet file."""
    rel = path.resolve().relative_to(SNIPPETS_DIR.resolve())
    return SNIPPETS_DIR / rel.parts[0] if len(rel.parts) > 1 else SNIPPETS_DIR


def bare_expressions(code: str) -> list[int]:
    """Return line numbers of statements that are bare expressions.

    Scripts do not echo values, so ``df.shape`` alone shows nothing.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    lines = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and not isinstance(
            node.value, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom, ast.Constant)
        ):
            lines.append(node.lineno)
    return lines


def static_checks(page: Page) -> list[str]:
    failures: list[str] = []
    for block in page.blocks:
        if block.is_output or block.is_expected:
            prev = page.blocks[block.index - 1] if block.index else None
            lines = block.content.rstrip().split("\n")
            # Python's own exception message (last line after raises=) may be long
            exempt = len(lines) if prev is not None and prev.flags.get("raises") else 0
            for number, line in enumerate(lines, start=1):
                if number == exempt:
                    continue
                if len(line.rstrip()) > MAX_OUTPUT_WIDTH:
                    failures.append(
                        f"{loc(block)}: output line {number} is "
                        f"{len(line.rstrip())} chars (max {MAX_OUTPUT_WIDTH})"
                    )
        if block.is_output:
            prev = page.blocks[block.index - 1] if block.index else None
            if prev is None or not prev.runs or prev.lang == "pycon":
                failures.append(
                    f"{loc(block)}: Output block does not follow a block that runs"
                )
        path = snippet_path(block)
        if path is not None:
            if not path.is_file():
                failures.append(f"{loc(block)}: snippet file {path} not found")
            else:
                try:
                    path.resolve().relative_to(SNIPPETS_DIR.resolve())
                except ValueError:
                    failures.append(f"{loc(block)}: file= must be in python/snippets/")
                shown = normalize_output(block.content)
                real = normalize_output(path.read_text(encoding="utf-8"))
                if shown != real:
                    failures.append(
                        f"{loc(block)}: block content differs from {path.name}\n"
                        + diff(real, shown, "file", "block")
                    )
        syntax_demo = block.flags.get("raises") in SYNTAX_ERRORS
        if block.is_python and block.runs and path is None and not syntax_demo:
            try:
                ast.parse(block.content)
            except SyntaxError as exc:
                failures.append(f"{loc(block)}: syntax error: {exc}")
            for lineno in bare_expressions(block.content):
                failures.append(
                    f"{loc(block)}: code line {lineno} is a bare expression; "
                    "use print()"
                )
        if block.flags.get("raises") and not block.runs:
            failures.append(f"{loc(block)}: raises= on a block that does not run")
    return failures


# ---------------------------------------------------------------------------
# segments and jobs
# ---------------------------------------------------------------------------
def segment_of(page: Page, block: CodeBlock) -> int:
    """Index of the last H1–H3 heading before the block (−1 if none)."""
    seg = -1
    for idx, heading in enumerate(page.headings):
        if heading.line > block.line:
            break
        if heading.level <= 3:
            seg = idx
    return seg


def block_job(page: Page, block: CodeBlock) -> dict[str, Any]:
    job: dict[str, Any] = {
        "id": block.index,
        "filename": f"<{page.rel}:{block.line}>",
        "raises": block.flags.get("raises"),
        "stderr": bool(block.flags.get("stderr")),
    }
    path = snippet_path(block)
    if path is not None:
        job["kind"] = "file"
        job["script"] = path.resolve().relative_to(snippet_group(path)).as_posix()
        job["args"] = shlex.split(str(block.flags.get("args", "")))
    elif block.lang == "pycon":
        job["kind"] = "pycon"
        job["code"] = block.content
    elif block.is_python:
        job["kind"] = "python"
        job["code"] = block.content
    else:
        job["kind"] = "shell"
        job["code"] = block.content
    return job


def build_segments(page: Page) -> list[dict[str, Any]]:
    runnable = [b for b in page.blocks if b.runs]
    if page.kind == "page":
        return [
            {
                "name": "page",
                "setup": [],
                "blocks": [block_job(page, b) for b in runnable],
            }
        ]
    setup_blocks = [b for b in runnable if b.is_setup]
    setup_jobs = [block_job(page, b) for b in setup_blocks]
    segments: list[dict[str, Any]] = []
    if setup_blocks:
        segments.append({"name": "setup", "setup": [], "blocks": setup_jobs})
    groups: dict[int, list[CodeBlock]] = {}
    for block in runnable:
        if block.is_setup:
            continue
        groups.setdefault(segment_of(page, block), []).append(block)
    for seg, blocks in groups.items():
        name = page.headings[seg].text if seg >= 0 else "preamble"
        segments.append(
            {
                "name": name,
                "setup": setup_jobs,
                "blocks": [block_job(page, b) for b in blocks],
            }
        )
    return segments


def prepare_workdir(page: Page) -> Path:
    workdir = Path(tempfile.mkdtemp(prefix="verify-"))
    if DATA_DIR.is_dir():
        shutil.copytree(DATA_DIR, workdir / "data")
    groups: set[Path] = set()
    for block in page.blocks:
        path = snippet_path(block)
        if path is not None and path.is_file():
            groups.add(snippet_group(path))
    extra = page.frontmatter.get("snippets") or []
    for name in [extra] if isinstance(extra, str) else extra:
        groups.add(SNIPPETS_DIR / str(name))
    for group in sorted(groups):
        if group.is_dir():
            shutil.copytree(
                group,
                workdir,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"),
            )
    return workdir


def child_env() -> dict[str, str]:
    env = dict(os.environ)
    bin_dir = str(Path(sys.executable).parent)
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    env.update(
        {
            "MPLBACKEND": "Agg",
            "PYTHONIOENCODING": "utf-8",
            "NO_COLOR": "1",
            "TERM": "dumb",
            "COLUMNS": "100",
            "MLFLOW_DISABLE_AGENT_HINT": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            # Speed only: HistGradientBoosting, LightGBM and XGBoost give bit-identical
            # results for any thread count; capping threads stops oversubscription.
            "OMP_NUM_THREADS": env.get("OMP_NUM_THREADS", "2"),
        }
    )
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONWARNINGS", None)
    env.pop("FORCE_COLOR", None)
    return env


# ---------------------------------------------------------------------------
# comparison helpers
# ---------------------------------------------------------------------------
def diff(expected: str, actual: str, a: str = "shown", b: str = "actual") -> str:
    lines = list(
        difflib.unified_diff(
            expected.split("\n"), actual.split("\n"), a, b, lineterm="", n=2
        )
    )
    if len(lines) > 60:
        lines = lines[:60] + [f"... ({len(lines) - 60} more diff lines)"]
    return "\n".join("      " + line for line in lines)


def mask_timing(text: str) -> str:
    return TIMING_RE.sub("<time>", text)


def collapse_tracebacks(transcript: str) -> str:
    """Keep only the header and last line of each traceback in a REPL log."""
    out: list[str] = []
    lines = transcript.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("Traceback (most recent call last):"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith(">>>"):
                j += 1
            chunk = [x for x in lines[i:j] if x.strip()]
            out.extend([line, "  ...", chunk[-1] if len(chunk) > 1 else ""])
            i = j
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def compare_results(
    page: Page, results: dict[int, dict[str, Any]]
) -> tuple[list[str], dict[int, str]]:
    failures: list[str] = []
    actual_by_block: dict[int, str] = {}
    for block in page.blocks:
        if not block.runs:
            continue
        if block.index not in results:
            failures.append(
                f"{loc(block)}: block did not run (earlier crash or timeout)"
            )
            continue
        res = results[block.index]
        if res.get("error"):
            failures.append(f"{loc(block)}: error\n{indent(res['error'])}")
            continue
        raises = block.flags.get("raises")
        stdout = res.get("stdout", "")
        if raises:
            if not res.get("exc_names"):
                failures.append(
                    f"{loc(block)}: expected {raises} but nothing was raised"
                )
                continue
            stdout = stdout + ("" if not stdout or stdout.endswith("\n") else "\n")
            stdout += res.get("exc_line") or ""
        if res.get("stderr", "").strip():
            failures.append(
                f"{loc(block)}: wrote to stderr (warnings or logs)\n"
                + indent(res["stderr"])
            )
        if block.lang == "pycon":
            want = collapse_tracebacks(normalize_output(block.content))
            got = collapse_tracebacks(normalize_output(stdout))
            if want != got:
                failures.append(
                    f"{loc(block)}: REPL transcript differs\n{diff(want, got)}"
                )
            continue
        actual = normalize_output(stdout)
        actual_by_block[block.index] = actual
        out_block = output_for(page, block)
        if out_block is None:
            if actual:
                failures.append(
                    f"{loc(block)}: prints output but no Output block follows\n"
                    + indent(actual[:2000])
                )
            continue
        expected = normalize_output(out_block.content)
        if not actual:
            failures.append(
                f"{loc(block)}: Output block shown but block prints nothing"
            )
            continue
        masked = is_masked(page, block)
        left, right = (
            (mask_timing(expected), mask_timing(actual))
            if masked
            else (expected, actual)
        )
        if left != right:
            failures.append(f"{loc(block)}: output differs\n{diff(expected, actual)}")
    return failures, actual_by_block


def is_masked(page: Page, block: CodeBlock) -> bool:
    """True when durations in this block's output are masked before comparing."""
    return bool(block.flags.get("timing")) or block_job(page, block)["kind"] == "shell"


def expected_checks(page: Page, actual_by_block: dict[int, str]) -> list[str]:
    failures: list[str] = []
    for block in page.blocks:
        if not block.is_expected:
            continue
        seg = segment_of(page, block)
        want = normalize_output(block.content)
        later = [
            b
            for b in page.blocks[block.index + 1 :]
            if segment_of(page, b) == seg and b.index in actual_by_block
        ]
        if not later:
            # e.g. a project brief that shows the target report above the solution
            later = [
                b
                for b in page.blocks[block.index + 1 :]
                if b.in_solution and b.index in actual_by_block
            ]
        if not later:
            failures.append(f"{loc(block)}: Expected output has no solution that runs")
            continue
        masked = {b.index for b in later if is_masked(page, b)}
        singles = {
            mask_timing(actual_by_block[b.index])
            if b.index in masked
            else actual_by_block[b.index]
            for b in later
        }
        solution = [b for b in later if b.in_solution]
        combined = normalize_output(
            "\n".join(
                actual_by_block[b.index] for b in solution if actual_by_block[b.index]
            )
        )
        if any(b.index in masked for b in solution):
            combined = mask_timing(combined)
        matches = (
            want in singles
            or mask_timing(want) in singles
            or want == combined
            or mask_timing(want) == combined
        )
        if not matches:
            target = combined or actual_by_block[later[0].index]
            failures.append(
                f"{loc(block)}: Expected output does not match the solution output\n"
                + diff(want, target, "expected", "solution")
            )
    return failures


def figure_checks(page: Page, fig_dir: Path) -> list[str]:
    failures: list[str] = []
    produced = sorted(p.name for p in fig_dir.glob("*")) if fig_dir.is_dir() else []
    prefix = f"generated/{page.slug}/"
    for name in produced:
        if prefix + name not in page.text:
            failures.append(
                f"figure {prefix}{name} was generated but the page does not show it "
                "(add <Figure> or <PlotlyEmbed> after its code block)"
            )
    for match in GENERATED_REF_RE.finditer(page.text):
        ref = match.group(1)
        if ref.startswith(page.slug + "/") and ref.split("/")[-1] not in produced:
            failures.append(f"page shows generated/{ref} but no code block produced it")
    return failures


def indent(text: str) -> str:
    return "\n".join("      " + line for line in text.rstrip().split("\n"))


# ---------------------------------------------------------------------------
# lint
# ---------------------------------------------------------------------------
def lint_page(page: Page) -> list[str]:
    blocks = [
        b
        for b in page.blocks
        if b.is_python
        and b.runs
        and snippet_path(b) is None
        and not b.flags.get("nolint")
        and b.flags.get("raises") not in SYNTAX_ERRORS
    ]
    if not blocks:
        return []
    ruff = shutil.which("ruff", path=str(Path(sys.executable).parent)) or shutil.which(
        "ruff"
    )
    if ruff is None:
        return ["ruff not found; install requirements"]
    with tempfile.TemporaryDirectory(prefix="verify-lint-") as tmp:
        names: dict[str, CodeBlock] = {}
        for block in blocks:
            name = f"block_{block.index:04d}.py"
            (Path(tmp) / name).write_text(block.content + "\n", encoding="utf-8")
            names[name] = block
        proc = subprocess.run(
            [
                ruff,
                "check",
                "--isolated",
                "--no-cache",
                "--output-format",
                "json",
                "--target-version",
                "py312",
                "--line-length",
                "88",
                "--select",
                LINT_SELECT,
                "--ignore",
                LINT_IGNORE,
                ".",
            ],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        try:
            findings = json.loads(proc.stdout or "[]")
        except json.JSONDecodeError:
            return [f"ruff failed: {proc.stderr.strip()}"]
    failures = []
    for item in findings:
        block = names.get(Path(item["filename"]).name)
        if block is None:
            continue
        row = item["location"]["row"]
        failures.append(
            f"{loc(block)}: ruff {item['code']} at code line {row}: {item['message']}"
        )
    return failures


# ---------------------------------------------------------------------------
# page driver
# ---------------------------------------------------------------------------
def cache_key(page: Page) -> str:
    digest = hashlib.sha256()
    digest.update(page.text.encode())
    for path in (RUNNER, Path(__file__), Path(__file__).with_name("mdxtools.py")):
        digest.update(path.read_bytes())
    if DATA_DIR.is_dir():
        for path in sorted(DATA_DIR.rglob("*")):
            if path.is_file():
                stat = path.stat()
                digest.update(f"{path.name}{stat.st_size}{stat.st_mtime_ns}".encode())
    for block in page.blocks:
        path = snippet_path(block)
        if path is not None and path.is_file():
            for item in sorted(snippet_group(path).rglob("*")):
                if item.is_file() and "__pycache__" not in item.parts:
                    digest.update(item.read_bytes())
    return digest.hexdigest()


def verify_page(
    path: Path, *, max_seconds: float, lint: bool, cache: dict[str, str] | None
) -> PageResult:
    page = parse_file(path)
    result = PageResult(rel=page.rel)
    key = cache_key(page) if cache is not None else ""
    if cache is not None and cache.get(page.rel) == key:
        result.cached = True
        result.blocks_run = sum(1 for b in page.blocks if b.runs)
        return result
    result.failures.extend(static_checks(page))
    fig_dir = GENERATED_DIR / page.slug
    segments = build_segments(page)
    run_count = sum(len(s["blocks"]) for s in segments)
    if fig_dir.exists():
        shutil.rmtree(fig_dir)
    if run_count:
        all_code = "\n".join(b.content for b in page.blocks if b.runs)
        job = {
            "segments": segments,
            "fig_dir": str(fig_dir),
            "uses_matplotlib": bool(
                re.search(r"matplotlib|seaborn|plt\.|\.plot\(", all_code)
            ),
            "uses_plotly": "plotly" in all_code,
        }
        workdir = prepare_workdir(page)
        job_file = workdir / ".verify-job.json"
        results_file = workdir / ".verify-results.jsonl"
        job_file.write_text(json.dumps(job), encoding="utf-8")
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, str(RUNNER), str(job_file), str(results_file)],
                cwd=workdir,
                env=child_env(),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=max_seconds * 3,
            )
            leaked = (proc.stdout + proc.stderr).strip()
            if proc.returncode != 0:
                result.failures.append(f"runner crashed:\n{indent(leaked)}")
            elif leaked:
                result.failures.append(
                    "output written outside Python's sys.stdout/sys.stderr "
                    f"(native library logs?):\n{indent(leaked[:3000])}"
                )
        except subprocess.TimeoutExpired:
            result.failures.append(f"page timed out after {max_seconds * 3:.0f}s")
        result.seconds = time.perf_counter() - start
        results: dict[int, dict[str, Any]] = {}
        if results_file.exists():
            for line in results_file.read_text(encoding="utf-8").splitlines():
                item = json.loads(line)
                results[item["id"]] = item
        shutil.rmtree(workdir, ignore_errors=True)
        failures, actual = compare_results(page, results)
        result.failures.extend(failures)
        result.failures.extend(expected_checks(page, actual))
        result.blocks_run = run_count
        if result.seconds > max_seconds:
            result.failures.append(
                f"page took {result.seconds:.1f}s (limit {max_seconds:.0f}s)"
            )
    elif any(b.is_expected for b in page.blocks):
        result.failures.extend(expected_checks(page, {}))
    result.failures.extend(figure_checks(page, fig_dir))
    if lint:
        result.failures.extend(lint_page(page))
    if cache is not None and result.ok:
        cache[page.rel] = key
    return result


def select_pages(args: argparse.Namespace) -> list[Path]:
    pages: list[Path] = []
    for value in args.page or []:
        path = Path(value)
        if not path.is_absolute():
            path = (
                (Path.cwd() / path)
                if (Path.cwd() / path).exists()
                else REPO_ROOT / path
            )
        if path.is_dir():
            pages.extend(iter_doc_pages(path))
        else:
            pages.append(path)
    if args.module:
        dirs = module_dirs()
        for value in args.module:
            number = int(value)
            if number not in dirs:
                raise SystemExit(f"unknown module {value}")
            if dirs[number].is_dir():
                pages.extend(iter_doc_pages(dirs[number]))
    if not args.page and not args.module:
        pages = iter_doc_pages(DOCS_DIR)
    return sorted(set(pages))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--page", action="append", help="MDX page or folder (repeatable)"
    )
    parser.add_argument("--module", action="append", help="module number, e.g. 01")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument("--max-seconds", type=float, default=60.0)
    parser.add_argument("--no-lint", action="store_true", help="skip ruff on blocks")
    parser.add_argument(
        "--cache", action="store_true", help="skip pages unchanged since they passed"
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="only show failures")
    args = parser.parse_args(argv)

    pages = select_pages(args)
    if not pages:
        print("No pages found.")
        return 1
    cache: dict[str, str] | None = None
    if args.cache:
        try:
            cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cache = {}
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [
            pool.submit(
                verify_page,
                page,
                max_seconds=args.max_seconds,
                lint=not args.no_lint,
                cache=cache,
            )
            for page in pages
        ]
        results = []
        for future in futures:
            res = future.result()
            results.append(res)
            status = "PASS" if res.ok else "FAIL"
            note = " (cached)" if res.cached else f", {res.seconds:.1f}s"
            if not res.ok or not args.quiet:
                print(
                    f"{status}  {res.rel}  ({res.blocks_run} blocks{note})", flush=True
                )
            for failure in res.failures:
                print(f"   - {failure}", flush=True)
    if cache is not None:
        CACHE_FILE.write_text(
            json.dumps(cache, indent=0, sort_keys=True), encoding="utf-8"
        )
    failures = sum(len(r.failures) for r in results)
    failed_pages = sum(1 for r in results if not r.ok)
    blocks = sum(r.blocks_run for r in results)
    elapsed = time.perf_counter() - start
    print(
        f"\nSummary: {len(results)} pages, {blocks} blocks run, {failures} failures, "
        f"{failed_pages} failed pages ({elapsed:.1f}s)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
