# Decisions

Choices made where `prompt.md` left room. Each entry gives the choice and the reason.

## Tooling and environment

1. **Python 3.13 in `.venv`, created with uv.** Python 3.13 was the newest interpreter on the build machine and satisfies "3.12+". The code targets 3.12 (`ruff target-version = "py312"`), so learners on 3.12 can run it.
2. **Pinned library versions are the latest stable releases at build time** (pandas 3.1, NumPy 2.5, polars 2.1, scikit-learn 1.9, PyTorch 2.15 and others; see `python/requirements.txt`). All output in the course comes from these versions.
3. **PyTorch CPU wheel.** macOS wheels on PyPI are CPU-only. `requirements.txt` documents the `--index-url https://download.pytorch.org/whl/cpu` command for Linux and Windows instead of embedding an extra index, because uv prefers an extra index for every package and could pull other packages from it.
4. **macOS needs `libomp`** (`brew install libomp`) for XGBoost and LightGBM. The install page says so.
5. **PyYAML is pinned** because the MDX tools parse frontmatter with it.
6. **One `ruff.toml` at the repo root** (rules E, F, W, I, B, UP; line length 88; target py312) covers `ruff check python/`.

## Site

7. **`src/data/curriculum.json` is the single source of truth** for Parts, modules and capstones. The Astro sidebar and `audit_content.py` both read it. The sidebar only lists pages that exist, so a partial build never fails.
8. **Capstones are one page each** (`capstones/NN-slug.mdx`) plus `capstones/index.mdx`. A capstone is one long project, so one page keeps the brief, milestones, rubric and solution together.
9. **Master cheat sheet pages live in sub-folders** `cheatsheet/python/`, `oop/`, `data/`, `ml/`, `decisions/`, plus `index`, `ml-workflow` and `printable`.

## Verifier (`python/verify_docs.py`)

10. **A page runs in one subprocess.** On exercise, checkpoint and project pages each H2/H3 section gets a fresh `__main__` module (fresh globals) inside that one process, after the `setup` blocks. Starting a new interpreter per exercise would cost 1–3 s of imports each and break the 60-second page budget. Imported modules stay cached, which does not change results because setup code runs again for each section.
11. **The working directory is a temporary folder with a copy of `public/data/` at `data/`.** Code that writes files cannot change the published datasets.
12. **Each namespace is a real `__main__` module in `sys.modules`**, so `pickle`, `dataclasses` and `logging` behave as they do in a learner's script.
13. **stdout and stderr go through a persistent proxy**, so a `logging` handler created in one block still writes to the right place in later blocks.
14. **Anything on stderr fails the block** (warnings, logs), unless the block has the `stderr` flag, which merges stderr into the shown output. This enforces "no warnings in any output". Output written by native code outside `sys.stdout` also fails the page.
15. **Extra meta flags** beyond the four in `prompt.md`:
    - `args="..."`: command-line arguments for a `file=` script.
    - `run` on a `bash` block: the verifier runs it with bash in the working directory and compares stdout+stderr with the next Output block. Used for `pytest`, `ruff`, `mypy` and CLI demos.
    - `stderr`: merge stderr into the output (logging demos).
    - `timing`: mask durations (`0.42s`, `12 ms`) before comparing. Shell blocks always mask durations, because pytest prints run times.
    - `nolint`: skip the ruff check for a block that shows bad code on purpose.
    - `pycon` blocks replay a `>>>` REPL session in a fresh namespace and compare the transcript. Tracebacks are compared by their last line.
16. **Snippet groups.** `file=python/snippets/<group>/x.py` copies the whole `python/snippets/<group>/` folder into the working directory and runs `python x.py`. Learners see the same command they would type in their project folder.
17. **"Expected output" rule.** It must equal the real stdout of one block that runs after it in the same exercise, or the combined stdout of all solution blocks.
18. **Extra checks:** bare expressions in a script block fail (they print nothing in a script); output lines longer than 100 characters fail; runnable blocks are checked with ruff (`E4,E7,E9,E501,F,W,B,UP`, with the cross-block rules `F821,F401,E402,F811,F841` and `B905` off); each page must run in under 60 s; every generated figure must be shown on the page.

## Content conventions

19. **Exercise IDs:** `M24-W03` (warm-up), `M24-C07` (core), `M24-X02` (challenge). `X` marks challenge because `C` is taken by core. Checkpoint exercises use `P4-07`.
20. **Fixed H2 names** on lessons, projects and capstones, so the audit can check structure. See `AUTHORING.md`.
21. **American English spelling** (analyze, color, behavior) across the course, to match Python and library documentation.
22. **"Predict the output" exercises use Acceptance criteria**, not an Expected output block above the code, so the answer stays hidden until the learner opens the solution.
23. **tzdata is pinned** so `zoneinfo` works on Windows, which has no system time-zone database.
24. **Shown output comes from Python 3.13.** Where 3.12 prints something different (for example the newer "Did you mean" hints), the page says so.
25. **Machine-specific paths are masked.** The verifier shows its temporary working folder as `/path/to/my-course`, so real tracebacks show where the learner's own path appears.
26. **minilearn increments.** Module 18 builds `Dataset`, `StandardScaler`, a 1-feature `LinearRegression` and metrics; 19 adds `BaseEstimator`, the mixins and `KNNClassifier`; 20 adds `Pipeline` and a `Vector` with dunders; 21 adds dataclasses, enums and `train_test_split`; 22 assembles the library with patterns (factory, strategy, template method, callbacks). Each project page restates the code it needs, so every page runs alone.
27. **Module 13 ships its own `pyproject.toml` with ruff settings** in `python/snippets/m13/`, as a learner project would. It excludes the deliberately messy demo files from folder runs and the repo gate. A file named on the command line is still checked, so the demo uses plain `ruff check messy.py`.
28. **The data dictionary is a site page** (`/start-here/data-dictionary/`), built from `python/DATA_DICTIONARY.md`, so lessons can link the column definitions and facts they cite.
29. **The verifier uses Python's default warning filters**, as a learner's `python script.py` does. A warning that Python hides by default is not shown to learners, so it does not fail a page. Authors still avoid known library deprecations (for example seaborn's `boxplot` under matplotlib 3.11) where a clean alternative exists.
30. **One lesson block uses a DuckDB extension** (`ATTACH ... (TYPE sqlite)` in module 30). DuckDB downloads the extension once on first use. The page tells learners. Verification needs that one-time download (it is cached in `~/.duckdb`).
31. **The verifier caps OpenMP at 2 threads** (`OMP_NUM_THREADS=2`). HistGradientBoosting, LightGBM and XGBoost give bit-identical predictions for any thread count (checked), so output does not change. The cap stops thread oversubscription when many pages run in parallel.
32. **The audit checks table cell counts.** An unescaped `|` inside inline code splits a GFM table cell, and the MDX compiler does not catch it. Write `\|` inside code in tables.
33. **`httpx2` is pinned.** Starlette (FastAPI) 2026 versions warn that `starlette.testclient` with plain `httpx` is deprecated and ask for `httpx2`. Pinning it keeps module 44 and capstone 8 warning-free.
34. **Course code blocks stay compact.** `prompt.md` asks for compact code blocks with one-line comments. The general blank-line layout rule for brace-delimited code does not apply to learner-facing Python snippets. Python code follows PEP 8 and ruff.
35. **Figures are regenerated on every verifier run.** Plotly HTML uses a fixed `div_id`, so it is byte-stable. A few seaborn plots draw bootstrap confidence bands; their pixels can differ slightly between runs where no `seed=` is passed. Printed output is never affected.
36. **Mermaid diagrams keep at least 62% of their natural width** and scroll inside their box on narrow screens, so labels stay readable (about 10 px or more) on phones. Long chains use top-to-bottom layout.
37. **macOS: PyTorch and LightGBM can crash in one process** (both use OpenMP). Pages that mix them import LightGBM first and use `torch.set_num_threads(1)`. The install page explains this.
