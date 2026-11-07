# Authoring guide

This guide is the contract for every content page. `prompt.md` gives the goals. This file gives the exact formats that `python/verify_docs.py` and `python/audit_content.py` check. Module 01 (`src/content/docs/python-foundations/01-python-basics/`) is the style reference.

## 1. Files per module

A module lives in `src/content/docs/<part-dir>/<NN-slug>/` (see `src/data/curriculum.json`) and has 4 pages:

| File | Purpose | `sidebar.order` |
|---|---|---|
| `index.mdx` | lesson | 1 |
| `exercises.mdx` | 25+ exercises | 2 |
| `project.mdx` | mini-project | 3 |
| `cheatsheet.mdx` | module quick reference | 4 |

Also write:

- `src/data/glossary/mNN.json`: the new terms of the module, as `[{"term": "...", "definition": "One plain sentence.", "module": NN}]`. Define each term on first use in the lesson too.
- `python/snippets/mNN/...`: scripts that must run as real files (multiprocessing, `__main__` demos, CLIs, pytest files, packages).

Frontmatter on every page:

```yaml
---
title: "01. Python basics"          # lesson: "NN. Title"; others: "NN. Title — Exercises" etc.
description: One sentence for search results and link previews.
sidebar:
  order: 1
---
```

Optional frontmatter keys read by the verifier:

- `verify: page` or `verify: sections` sets how the page's blocks run: in one namespace, or each H2/H3 section in a fresh one. The default is `sections` for `exercises`, `checkpoint` and `project` pages, and `page` otherwise.
- `snippets: m22` (or a list) copies `python/snippets/m22/` into the working folder even when no `file=` block points at it, so inline code can import that package.

Imports go right after the frontmatter. Use only the ones you need:

```mdx
import { Aside, Badge, Card, CardGrid, LinkCard, Steps, TabItem, Tabs } from '@astrojs/starlight/components';
import ModuleProgress from '~/components/ModuleProgress.astro';
import Figure from '~/components/Figure.astro';
import PlotlyEmbed from '~/components/PlotlyEmbed.astro';
```

## 2. Code blocks

### Rules

- Every `python` block runs as written on Python 3.12+ with the pinned libraries in `python/requirements.txt`. Test against the installed versions (pandas 3.x, NumPy 2.x, polars 2.x, scikit-learn 1.9). Do not trust memory for APIs or output.
- **Never invent output.** Run the verifier and paste the real output.
- Show values with `print()`. A bare expression (`df.shape` on its own line) fails the verifier, because a script prints nothing for it.
- Python blocks of a lesson page run top to bottom in one namespace. Later blocks can use earlier variables.
- Put the output of a block in the **next** fenced block, titled exactly `Output`:

  ````mdx
  ```python
  print(round(21.456, 1))
  ```

  ```text title="Output"
  21.5
  ```
  ````

- A block that prints nothing has **no** Output block. Output lines must be at most 100 characters (the exception line after a `raises=` block is exempt).
- Nothing may go to stderr: no warnings, no log lines, no progress bars. Silence libraries the documented way (`verbose=-1` for LightGBM, `optuna.logging.set_verbosity(optuna.logging.WARNING)`, `verbose=0`, and so on). Fix the cause of a warning; do not filter it.
- Reproducible: `rng = np.random.default_rng(42)`, `random_state=42`, `torch.manual_seed(42)`. Do not print unordered things whose order can change between runs (sets of strings: print `sorted(...)`).
- Data paths are relative: `data/sales.csv`, `data/api/products_page_1.json`. The datasets are described in `python/DATA_DICTIONARY.md`. Reuse them. Write output files to the current folder or an `output/` folder, never into `data/`.
- pandas pages start with a setup block that fixes the display:

  ```python
  import pandas as pd

  pd.set_option("display.width", 100)
  pd.set_option("display.max_columns", 12)
  pd.set_option("display.precision", 3)
  ```

- Code is ruff-clean (line length 88, rules `E4,E7,E9,E501,F,W,B,UP`). Use type hints from Part 2 onward where they help.
- Modern APIs only. No deprecated calls.
- A page runs in under 60 seconds on a laptop CPU: small data, few epochs, few CV folds, `n_estimators` in the low hundreds at most.
- The verifier shows its temporary working folder as `/path/to/my-course` in all output, so real tracebacks of `file=` and `bash run` blocks read like a learner's terminal. Do not post-process output with `sed`.
- Never print absolute paths, timestamps of "now", memory addresses (`<object at 0x...>`) or anything else that changes between runs.

### Meta flags

Write flags after the language, next to `title="..."`. Expressive Code ignores them.

| Flag | Meaning |
|---|---|
| `norun` | Do not run: starter code, network code, pseudo-code, code that needs a terminal. Never follow it with an Output block. |
| `raises=ValueError` | The block must raise exactly this exception. Its Output block shows any printed lines, then the last traceback line, e.g. `ValueError: invalid literal for int() with base 10: 'abc'`. |
| `setup` | On exercise, checkpoint and project pages: runs before every exercise section. It must print nothing. |
| `file=python/snippets/mNN/name.py` | The block content must equal that file. The verifier copies `python/snippets/mNN/` into the working folder and runs `python name.py`. |
| `args="data/sales.csv --top 3"` | Command-line arguments for a `file=` block. |
| `stderr` | Show stderr in the output too (logging demos). On a `file=` block with `raises=`, it shows the full traceback, as the learner's terminal does. |
| `timing` | Durations such as `0.42s` or `12.5 ms` are masked when comparing. Use it only where a timing is the point. Prefer printing comparisons (`print(fast < slow)`). |
| `nolint` | Skip ruff for a block that shows bad style on purpose ("before" code in a refactoring example, a mutable-default bug). |

Other runnable kinds:

- ` ```bash run ` runs the commands with bash in the working folder (which holds `data/` and your snippet folder). Its Output block shows stdout and stderr. Durations are masked automatically. Use it for `python cli.py ...`, `pytest -q`, `ruff check`, `mypy`. A `bash` block without `run` is display-only and has no Output block. Always add `title="Terminal"` for clarity.
- ` ```pycon ` shows a REPL session (`>>>` and `...` prompts). The verifier replays it in a fresh namespace and checks every echoed line. Tracebacks are compared by their last line; write them as Python prints them.

### Highlighting

Use Expressive Code features where they help: `title="clean.py"`, line markers `{3-4}`, `ins={5}` / `del={4}` for before/after diffs, and `"text"` markers. Line numbers are on by default for code.

### Figures

`plt.show()` saves the current figure to `public/generated/<page-slug>/fig-NN.png` (NN counts from 01 per page, in order). Plotly's `fig.show()` writes `plotly-NN.html`. The page slug is the path below `src/content/docs/` without `.mdx`, for example `data-analysis/28-visualization/index`. Show each one directly after its code block (and after its Output block, if any):

```mdx
<Figure src="generated/data-analysis/28-visualization/index/fig-01.png" alt="Monthly revenue rises from 40k to 75k with a December peak." caption="Monthly revenue, 2023–2024." />

<PlotlyEmbed src="generated/data-analysis/28-visualization/index/plotly-01.html" title="Revenue by region, interactive" />
```

Alt text describes what the chart shows, not "a chart". Always call `plt.show()` once per figure; do not call `savefig` into `public/`.

## 3. Lesson page (`index.mdx`)

Use exactly these H2 headings, in this order:

1. `## What you will learn` — 3–6 bullets.
2. `## Prerequisites` — linked earlier modules or start-here pages.
3. `## Concepts` — one H3 per concept. Why before how. Tables, Mermaid diagrams or KaTeX where they help.
4. `## Worked examples` — at least 5 H3 examples, each:

   ```mdx
   ### Example 2 — Summarize sensor readings

   **Goal:** One sentence. The real-world scenario.

   #### Step 1 — Load the readings

   (one small code block, its Output block, 1–3 sentences on what happened and why)

   #### Step 2 — Compute the average

   ...

   **Common mistakes:**

   - Mistake and how to avoid it.
   ```

   Step headings are exactly `#### Step N — Verb phrase` (em dash `—`).
5. `## Pitfalls` — a table: `| Mistake | Symptom | Fix |`.
6. `## Where this is used beyond data science` — 2–4 bullets (web, automation, scripting, tooling).
7. `## Summary` — key takeaways as bullets.
8. `## Self-check questions` — at least 8. Each: `**Q1.** Question?` then `<details>` with `<summary>Answer</summary>`.
9. `## Track your progress` — `<ModuleProgress id="m01" />` (`mNN`).
10. `## Next steps` — links to `exercises/`, `project/`, `cheatsheet/` of this module and to the next module.

Teach every concept through a data or ML use case (sensor readings, customer records, sales). Show where the concept is used outside data science too.

## 4. Exercises page (`exercises.mdx`)

Structure: an intro, a `## Setup` section with a `python setup` block if the exercises share imports or data loading, then `## Warm-up` (8+), `## Core` (12+), `## Challenge` (5+). Each exercise is an H3 with this exact shape:

````mdx
### M01-W03 · Convert units

<Badge text="Warm-up" variant="tip" />

Task in 1–4 sentences. Give the input data in the text or in the starter.

```text title="Expected output"
21.5 °C is 70.7 °F
```

```python norun title="Starter"
celsius = 21.5
# TODO: convert to Fahrenheit and print the sentence
```

<details>
<summary>Hint 1</summary>

A nudge, not the answer.

</details>

<details>
<summary>Hint 2</summary>

A stronger nudge.

</details>

<details>
<summary>Solution</summary>

```python
celsius = 21.5
fahrenheit = celsius * 9 / 5 + 32
print(f"{celsius} °C is {fahrenheit:.1f} °F")
assert round(fahrenheit, 1) == 70.7
```

```text title="Output"
21.5 °C is 70.7 °F
```

**How it works:**

1. Step-by-step explanation.

**Alternative:** another approach, with code if useful (its own block + Output).

</details>
````

- IDs: `MNN-WNN` warm-up, `MNN-CNN` core, `MNN-XNN` challenge, numbered from 01 within each tier.
- Badges: `<Badge text="Warm-up" variant="tip" />`, `<Badge text="Core" variant="note" />`, `<Badge text="Challenge" variant="danger" />`.
- 1–3 hints, each in its own `<details>` with `<summary>Hint N</summary>`.
- Each exercise section runs in a fresh namespace after the `setup` blocks. The solution must be self-contained (plus setup).
- The `Expected output` block must equal the solution's real output. Use `**Acceptance criteria:**` with a list instead only when the output cannot be fixed text (for example a figure).
- **"Predict the output" exercises must not reveal the answer.** Do not put an `Expected output` block before the solution. Use `**Acceptance criteria:**` instead (for example "Write your prediction line by line, then run the code. Your prediction matches the Output in the solution."). The real output appears only inside the Solution.
- Solutions end with `assert` checks.
- `TODO` is allowed only inside `norun` starter blocks.
- Mix exercise types: write the code, predict the output, fix the bug, refactor, interpret a result, choose a method and justify it. Name the type in the task ("Predict the output:", "Fix the bug:").
- Do not use H2 or H3 headings inside an exercise; they split sections. Use bold text or H4.

## 5. Mini-project page (`project.mdx`)

H2 headings, in order: `## Brief`, `## Dataset`, `## Requirements`, `## Step plan`, `## Rubric` (a table), `## Stretch goals`, `## Reference solution`. The reference solution sits in `<details>` with `<summary>Reference solution</summary>` and runs (its blocks are verified). Project pages run each H2/H3 section in a fresh namespace; keep the whole solution under the one `## Reference solution` H2 with no H3 inside it, or set `verify: page` in the frontmatter to run the page in one namespace.

## 6. Module cheat sheet (`cheatsheet.mdx`)

Dense and deeper than the master cheat sheet section. Must have:

- `## Quick lookup` with a table whose header is `| I want to… | Use… |` (more columns allowed).
- Topic sections: tables and compact code blocks with one-line comments. Runnable snippets are verified like any page, so make them small and correct.
- `## Gotchas`.

## 7. MDX rules

- Spelling: American English (analyze, color, behavior).

- Escape `{`, `}` and `<` in prose (`\{`, `\}`, `&lt;`) or put them in inline code. In tables too.
- A blank line before and after every fenced block inside JSX components and `<details>`.
- `$` starts math. Write money as `USD 120` or put it in inline code; `\$` also works.
- Inline math: `$\bar{x}$`. Display math: `$$` on its own lines.
- Mermaid: a ` ```mermaid ` block. Keep labels short; quote labels with special characters (`A["fit()"]`).
- Internal links are absolute with a trailing slash: `[NumPy](/data-analysis/23-numpy/)`. Link only to pages that exist or that the curriculum defines.
- Check syntax fast with `node scripts/check-mdx.mjs <files>`.

## 8. Checks before you finish a module

```bash
.venv/bin/python python/verify_docs.py --module NN
.venv/bin/python python/audit_content.py --module NN
node scripts/check-mdx.mjs src/content/docs/<part>/<NN-slug>
.venv/bin/ruff check python/snippets/mNN
```

All must report 0 failures. Do not run the full verifier or a full `npm run build`.
