"""Child process for verify_docs.py: runs the code blocks of one page.

Usage: ``python verify_runner.py JOB.json RESULTS.jsonl``

The job file lists segments. Each segment runs in a fresh ``__main__``
module namespace, after the page's setup code. Each block result is
appended to the results file as one JSON line, so partial results
survive a timeout.
"""

from __future__ import annotations

import codeop
import io
import json
import linecache
import os
import subprocess
import sys
import time
import traceback
import types
from pathlib import Path
from typing import Any


class StreamProxy(io.TextIOBase):
    """A stdout/stderr stand-in that writes to a switchable buffer.

    Logging handlers keep a reference to ``sys.stdout``/``sys.stderr``;
    a proxy keeps those handlers working across blocks.
    """

    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name
        self.target: io.StringIO = io.StringIO()

    @property
    def encoding(self) -> str:  # type: ignore[override]
        return "utf-8"

    def writable(self) -> bool:
        return True

    def isatty(self) -> bool:
        return False

    def write(self, text: str) -> int:  # type: ignore[override]
        return self.target.write(text)

    def flush(self) -> None:
        return None


WORKDIR_LABEL = "/path/to/my-course"
STDOUT = StreamProxy("<stdout>")
STDERR = StreamProxy("<stderr>")


def exception_line(exc: BaseException) -> str:
    """Return the last traceback line, as Python prints it."""
    etype = type(exc)
    stype = etype.__qualname__
    smod = etype.__module__
    if smod not in ("__main__", "builtins"):
        stype = f"{smod}.{stype}"
    lines: list[str] = []
    # from_exception keeps the traceback, so "Did you mean: ...?" hints appear
    for chunk in traceback.TracebackException.from_exception(
        exc
    ).format_exception_only():
        lines.extend(chunk.rstrip("\n").split("\n"))
    for line in reversed(lines):
        if line.startswith(stype):
            return line.rstrip()
    stripped = [line for line in lines if line.strip()]
    return stripped[-1].rstrip() if stripped else stype


def exception_names(exc: BaseException) -> list[str]:
    return [cls.__name__ for cls in type(exc).__mro__]


class Runner:
    """Executes blocks and records their output."""

    def __init__(self, job: dict[str, Any], results_path: Path) -> None:
        self.job = job
        self.results = results_path.open("a", encoding="utf-8")
        self.fig_dir = Path(job["fig_dir"])
        self.fig_count = 0
        self.plotly_count = 0
        self.env = dict(os.environ)
        self.workdir = Path.cwd()

    # ----- plotting patches -------------------------------------------------
    def install_patches(self) -> None:
        if self.job.get("uses_matplotlib"):
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            def show(*_args: Any, **_kwargs: Any) -> None:
                for num in plt.get_fignums():
                    fig = plt.figure(num)
                    self.fig_count += 1
                    self.fig_dir.mkdir(parents=True, exist_ok=True)
                    target = self.fig_dir / f"fig-{self.fig_count:02d}.png"
                    fig.savefig(target, dpi=110, bbox_inches="tight")
                plt.close("all")

            plt.show = show
        if self.job.get("uses_plotly"):
            from plotly.basedatatypes import BaseFigure

            def plotly_show(fig: Any, *_args: Any, **_kwargs: Any) -> None:
                self.plotly_count += 1
                self.fig_dir.mkdir(parents=True, exist_ok=True)
                target = self.fig_dir / f"plotly-{self.plotly_count:02d}.html"
                fig.write_html(
                    target,
                    include_plotlyjs="cdn",
                    full_html=True,
                    div_id=f"plotly-{self.plotly_count:02d}",  # stable output
                )

            BaseFigure.show = plotly_show

    def close_figures(self) -> None:
        if "matplotlib.pyplot" in sys.modules:
            sys.modules["matplotlib.pyplot"].close("all")

    # ----- namespaces -------------------------------------------------------
    def fresh_module(self) -> types.ModuleType:
        module = types.ModuleType("__main__")
        module.__dict__["__builtins__"] = __builtins__
        module.__dict__["__file__"] = str(self.workdir / "main.py")
        sys.modules["__main__"] = module
        return module

    # ----- block kinds ------------------------------------------------------
    def exec_code(self, code: str, module: types.ModuleType, filename: str) -> None:
        linecache.cache[filename] = (
            len(code),
            None,
            [line + "\n" for line in code.split("\n")],
            filename,
        )
        compiled = compile(code, filename, "exec", dont_inherit=True)
        exec(compiled, module.__dict__)

    def run_python(
        self, block: dict[str, Any], module: types.ModuleType
    ) -> dict[str, Any]:
        out = io.StringIO()
        err = out if block.get("stderr") else io.StringIO()
        STDOUT.target, STDERR.target = out, err
        error = None
        exc_line = None
        exc_names: list[str] = []
        try:
            self.exec_code(block["code"], module, block["filename"])
        except BaseException as exc:  # noqa: BLE001 - we report every failure
            exc_line = exception_line(exc)
            exc_names = exception_names(exc)
            if exc_names[0] != block.get("raises"):
                error = "".join(traceback.format_exception(exc))
        finally:
            for stream in (sys.stdout, sys.stderr):
                try:
                    stream.flush()
                except Exception:  # noqa: BLE001
                    pass
        return {
            "stdout": out.getvalue(),
            "stderr": "" if err is out else err.getvalue(),
            "error": error,
            "exc_line": exc_line,
            "exc_names": exc_names,
        }

    def run_pycon(self, block: dict[str, Any]) -> dict[str, Any]:
        """Replay a ``>>>`` transcript in a fresh namespace."""
        module = types.ModuleType("__main__")
        module.__dict__["__builtins__"] = __builtins__
        saved_main = sys.modules.get("__main__")
        sys.modules["__main__"] = module
        transcript: list[str] = []
        error = None
        lines = block["code"].split("\n")
        idx = 0
        try:
            while idx < len(lines):
                line = lines[idx]
                if not line.startswith(">>>"):
                    idx += 1
                    continue
                source_lines = [line[4:] if len(line) > 3 else ""]
                transcript.append(line)
                idx += 1
                while idx < len(lines) and lines[idx].startswith("..."):
                    source_lines.append(lines[idx][4:] if len(lines[idx]) > 3 else "")
                    transcript.append(lines[idx])
                    idx += 1
                source = "\n".join(source_lines)
                out = io.StringIO()
                STDOUT.target, STDERR.target = out, out
                try:
                    code = codeop.compile_command(source + "\n", "<stdin>", "single")
                    if code is None:
                        code = compile(source + "\n\n", "<stdin>", "single")
                    exec(code, module.__dict__)
                except BaseException as exc:  # noqa: BLE001
                    out.write("Traceback (most recent call last):\n")
                    out.write("  ...\n")
                    out.write(exception_line(exc) + "\n")
                produced = out.getvalue().rstrip("\n")
                if produced:
                    transcript.extend(produced.split("\n"))
                # skip the expected output lines in the source transcript
                while idx < len(lines) and not lines[idx].startswith(">>>"):
                    idx += 1
        finally:
            if saved_main is not None:
                sys.modules["__main__"] = saved_main
        return {
            "stdout": "\n".join(transcript),
            "stderr": "",
            "error": error,
            "exc_line": None,
            "exc_names": [],
        }

    def run_process(
        self, argv: list[str] | str, block: dict[str, Any], shell: bool
    ) -> dict[str, Any]:
        env = dict(self.env)
        try:
            proc = subprocess.run(
                argv,
                shell=shell,
                executable="/bin/bash" if shell else None,
                cwd=self.workdir,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=block.get("timeout", 120),
            )
        except subprocess.TimeoutExpired:
            return {
                "stdout": "",
                "stderr": "",
                "error": "process timed out",
                "exc_line": None,
                "exc_names": [],
            }
        stdout, stderr = proc.stdout, proc.stderr
        error = None
        exc_line = None
        exc_names: list[str] = []
        if shell:
            # A shell block shows everything the terminal shows.
            return {
                "stdout": stdout + stderr,
                "stderr": "",
                "error": None,
                "exc_line": None,
                "exc_names": [],
                "returncode": proc.returncode,
            }
        if proc.returncode != 0:
            lines = [line for line in stderr.splitlines() if line.strip()]
            exc_line = lines[-1].rstrip() if lines else f"exit code {proc.returncode}"
            name = exc_line.split(":", 1)[0].rsplit(".", 1)[-1]
            exc_names = [name]
            if block.get("raises") != name:
                error = f"script exited with {proc.returncode}:\n{stderr}"
            if block.get("stderr"):
                # show the full traceback; the last line is already in it
                exc_line = None
            else:
                stderr = ""
        if block.get("stderr"):
            stdout, stderr = stdout + stderr, ""
        return {
            "stdout": stdout,
            "stderr": stderr,
            "error": error,
            "exc_line": exc_line,
            "exc_names": exc_names,
        }

    def mask_paths(self, text: str) -> str:
        """Show the temporary working folder as a learner's project folder."""
        for path in sorted(
            {str(self.workdir), os.path.realpath(self.workdir)}, key=len
        )[::-1]:
            text = text.replace(path, WORKDIR_LABEL)
        return text

    # ----- main loop --------------------------------------------------------
    def record(
        self, block: dict[str, Any], result: dict[str, Any], start: float
    ) -> None:
        for key in ("stdout", "stderr", "error", "exc_line"):
            if isinstance(result.get(key), str):
                result[key] = self.mask_paths(result[key])
        result["id"] = block["id"]
        result["seconds"] = round(time.perf_counter() - start, 3)
        self.results.write(json.dumps(result) + "\n")
        self.results.flush()

    def run(self) -> None:
        self.install_patches()
        sys.stdout, sys.stderr = STDOUT, STDERR
        for segment in self.job["segments"]:
            module = self.fresh_module()
            setup_failed = None
            for setup in segment.get("setup", []):
                result = self.run_python(setup, module)
                if result["error"] or result["exc_line"]:
                    setup_failed = result["error"] or result["exc_line"]
                    break
            for block in segment["blocks"]:
                start = time.perf_counter()
                if setup_failed:
                    result = {
                        "stdout": "",
                        "stderr": "",
                        "error": f"setup failed:\n{setup_failed}",
                        "exc_line": None,
                        "exc_names": [],
                    }
                elif block["kind"] == "python":
                    result = self.run_python(block, module)
                elif block["kind"] == "pycon":
                    result = self.run_pycon(block)
                elif block["kind"] == "file":
                    argv = [sys.executable, block["script"], *block.get("args", [])]
                    result = self.run_process(argv, block, shell=False)
                else:
                    result = self.run_process(block["code"], block, shell=True)
                self.record(block, result, start)
            self.close_figures()
            os.chdir(self.workdir)
        sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
        self.results.close()


def main() -> None:
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    results = Path(sys.argv[2])
    here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if p and Path(p).resolve() != here]
    sys.path.insert(0, str(Path.cwd()))
    # inline blocks behave like a script run as `python main.py` (no arguments)
    sys.argv = ["main.py"]
    Runner(job, results).run()


if __name__ == "__main__":
    main()
