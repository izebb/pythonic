# One-shot build: The Ultimate Python for Data Science & Machine Learning Course

## Mode

This is a one-shot, autonomous build.

- Do not ask questions. Do not stop for approval.
- When something is unclear, choose the option that serves the learner best. Record the choice in `DECISIONS.md` and continue.
- Do not stop until every quality gate at the end of this prompt passes.
- Never leave stubs, placeholders, "TODO", "coming soon" or truncated sections in learner-facing content.
- Update `PROGRESS.md` after each module. If the run is interrupted, resume from it.
- Initialize a git repository. Commit after each completed milestone.

## Role

You are a senior Python engineer, data scientist, ML engineer and technical educator. You write precise, tested teaching material.

## Goal

Build a static course website: **"The Ultimate Python for Data Science & Machine Learning Guide"**.

After the course, a student:

1. Is proficient in Python as a general-purpose language: core language, standard library, OOP, testing, tooling and Pythonic idioms.
2. Can do professional data analysis with NumPy, pandas, Polars, SQL, statistics and visualization.
3. Can build, evaluate, tune, explain and ship machine learning models with scikit-learn, gradient boosting and PyTorch.

The course has three parts:

1. Lessons with step-by-step worked examples.
2. Many exercises per topic, with hints and full solutions.
3. A very solid cheat sheet. It is applied to data science and ML. Its Python, OOP, standard library and tooling sections are general-purpose and useful for any Python work.

## Audience

Absolute beginners in Python up to intermediate developers. No prior data science knowledge. Start from zero. Finish job-ready.

## Settings

- EXERCISES_PER_MODULE: 25 minimum (8 warm-up, 12 core, 5 challenge)
- WORKED_EXAMPLES_PER_MODULE: 5 minimum
- SELF_CHECK_QUESTIONS_PER_MODULE: 8 minimum
- CHECKPOINT_EXERCISES_PER_PART: 10 minimum
- PYTHON: 3.12+
- No playground: no in-browser code execution, no notebooks, no sandboxes. Students read the steps, copy the code and run it on their own machine.

## Tech stack

- **Site:** Astro (Vite-based) with the Starlight docs theme. Create it with `npm create astro@latest -- --template starlight`. Use the latest stable versions. Commit the lockfile.
- **Code highlighting:** Starlight's built-in Expressive Code. Enable titles, line markers, ins/del diff markers, copy buttons and the `@expressive-code/plugin-line-numbers` plugin. Use one light and one dark theme with good contrast.
- **Math:** `remark-math` + `rehype-katex`, with the KaTeX CSS.
- **Diagrams:** Mermaid, rendered client-side. Diagrams must be readable in light and dark mode.
- **Search:** Starlight's built-in Pagefind.
- **Link checking:** `starlight-links-validator`. A broken internal link fails the build.
- **Content:** MDX in `src/content/docs/`. Use Starlight components (`Tabs`, `TabItem`, `Aside`, `Steps`, `Card`, `CardGrid`, `LinkCard`, `Badge`) and native `<details>` for hints, answers and solutions.
- **Custom components:**
  - `ModuleProgress.astro`: checkboxes saved in localStorage. Wrap every storage call in try/catch so the page works without storage.
  - `Figure.astro`: shows a generated PNG with caption and alt text.
  - `PlotlyEmbed.astro`: shows a generated Plotly HTML file in an iframe.
  - Both media components prefix paths with `import.meta.env.BASE_URL`, so the site works under a sub-path.
- **Python tooling** in `python/`: pinned `requirements.txt`, `make_data.py`, `verify_docs.py`, `audit_content.py` and tests in `python/tests/`. Use a `.venv` (uv preferred). Install the CPU-only PyTorch wheel.

## Project structure

```
astro.config.mjs
package.json
src/
  components/ModuleProgress.astro
  components/Figure.astro
  components/PlotlyEmbed.astro
  content/docs/
    index.mdx                       # home: outcomes, course map, learning paths
    start-here/                     # install Python, uv/venv, VS Code, run scripts, get the data, how to study
    python-foundations/             # Part 1: NN-slug/ module folders + checkpoint.mdx
    python-advanced/                # Part 2
    oop/                            # Part 3
    data-analysis/                  # Part 4
    machine-learning/               # Part 5
    capstones/                      # Part 6
    cheatsheet/                     # master cheat sheet
    glossary.mdx
  styles/custom.css                 # print styles and small tweaks
public/
  data/                             # generated datasets for learners to download
  downloads/course-data.zip
  generated/                        # figures written by verify_docs.py
python/
  requirements.txt
  make_data.py
  verify_docs.py
  audit_content.py
  snippets/                         # code that must run as a real script
  tests/
DECISIONS.md
PROGRESS.md
README.md                           # how to install, run, verify, build and deploy
```

Each module folder has 4 pages:

- `index.mdx`: the lesson
- `exercises.mdx`
- `project.mdx`: the mini-project
- `cheatsheet.mdx`: the module quick reference (deeper than its master cheat sheet section)

Each Part has a `checkpoint.mdx`: at least 10 mixed exercises across the whole Part, plus a self-assessment rubric ("you are ready for the next Part when you can…").

## Curriculum

Teach every Python concept through a data science or ML use case. Examples: lists of sensor readings, dicts of customer records, a generator that streams a large CSV in chunks, a decorator that times a pipeline step, a class that models a dataset or a model.

In each lesson, also show where the concept is used outside data science (web, automation, scripting, tooling), so the skill transfers.

### Part 1 — Python foundations

- **01. Python basics:** running code, REPL vs scripts, variables, int/float/bool/str/None, operators, type conversion, input/output, comments.
- **02. Strings and text:** indexing, slicing, string methods, f-strings and format specs (number formatting for reports), encoding basics, cleaning messy text data.
- **03. Control flow:** if/elif/else, truthiness, match-case, for/while, range, enumerate, zip, break/continue, loop else.
- **04. Data structures:** list, tuple, dict, set, nested structures, unpacking, mutability, shallow vs deep copy, list/dict/set comprehensions, how to choose the right structure.
- **05. Functions:** parameters, defaults, keyword-only and positional-only parameters, `*args`/`**kwargs`, return values, scope (LEGB), closures, lambda, higher-order functions, map/filter/sorted with `key`, recursion, docstrings.
- **06. Errors and debugging:** reading tracebacks, built-in exceptions, try/except/else/finally, raise, custom exceptions, assert, `breakpoint()` and pdb, logging.
- **07. Files and data formats:** pathlib, `open` and `with`, text vs binary, csv, json, pickle, encodings, walking directories, processing a folder of files.
- **08. Modules, packages and environments:** imports, `if __name__ == "__main__"`, package layout, `pyproject.toml`, venv, uv, pip, requirements files, a CLI with argparse.
- **09. Standard library power tools:** collections (Counter, defaultdict, deque, namedtuple), itertools, functools (partial, reduce, lru_cache, cache), datetime and zoneinfo, re (regular expressions), math, statistics, random, os/sys/shutil, subprocess.

### Part 2 — Intermediate and advanced Python

- **10. Iterators and generators:** the iteration protocol, yield, generator expressions, lazy pipelines, itertools recipes, streaming big files.
- **11. Decorators and context managers:** functions as objects, decorators with and without arguments, `functools.wraps`, timing/retry/caching/validation decorators, `with`, contextlib.
- **12. Type hints:** built-in generics, `X | None`, Callable, TypedDict, Literal, generics, Protocol, mypy or pyright.
- **13. Pythonic code:** idioms, EAFP vs LBYL, PEP 8, ruff, common gotchas (mutable defaults, late-binding closures, `is` vs `==`, float precision, changing a list while you iterate over it), refactoring examples.
- **14. Testing with pytest:** assert, fixtures, parametrize, testing data-processing functions, `tmp_path`, `pytest.approx`, test layout, coverage basics.
- **15. Performance and concurrency:** big-O basics, timeit, cProfile, choosing data structures for speed, threading vs multiprocessing vs asyncio, concurrent.futures, the GIL in plain words.
- **16. APIs and web data:** HTTP basics, requests/httpx, JSON APIs, pagination, rate limits, retries, environment variables for secrets, parsing HTML with BeautifulSoup. Network code is `norun`. The runnable steps parse saved fixtures in `public/data/api/`.
- **17. Algorithms and data structures:** searching, sorting, binary search with bisect, stacks and queues with deque, heaps with heapq, hash maps, two pointers, sliding window, recursion vs iteration. Frame the problems with data.

### Part 3 — Object-oriented programming

- **18. Classes and objects:** class, instance, `__init__`, `self`, instance vs class attributes, methods, `@classmethod` (alternative constructors such as `from_csv`), `@staticmethod`, `@property` with validation, encapsulation conventions (`_x`, `__x`).
- **19. Inheritance and polymorphism:** inheritance, `super()`, method overriding, MRO, multiple inheritance and mixins, composition vs inheritance, duck typing, abstract base classes (abc), Protocols.
- **20. The Python data model:** dunder methods (`__repr__`, `__str__`, `__eq__`, `__hash__`, `__lt__` with `total_ordering`, `__len__`, `__getitem__`, `__iter__`, `__contains__`, `__call__`, `__enter__`/`__exit__`, arithmetic operators). Make objects behave like built-ins.
- **21. Dataclasses, enums and slots:** `@dataclass` (field, default_factory, frozen, order, slots, `__post_init__`), Enum, NamedTuple, `__slots__`, when to use which.
- **22. Design principles and patterns:** SOLID in Python, strategy, factory, template method, observer, pipeline/builder, dependency injection, how to avoid over-engineering.

**Running OOP project (modules 18–22):** build `minilearn`, a tiny scikit-learn-like library in pure Python. It has a `BaseEstimator` with `fit`/`predict`/`get_params`, a `StandardScaler` transformer, a 1-feature `LinearRegression`, a `KNNClassifier`, a `Pipeline` class and metrics functions. Module 34 rebuilds it with NumPy and scikit-learn's `BaseEstimator`/`TransformerMixin`. Module 42 shows PyTorch `nn.Module` as OOP.

### Part 4 — Data analysis

- **23. NumPy:** arrays, dtypes, indexing, slicing, boolean masks, fancy indexing, broadcasting, vectorization, aggregations and `axis`, reshape/stack/split, linear algebra (matmul, inv, solve, eig, SVD), random generation, speed vs loops.
- **24. pandas fundamentals:** Series, DataFrame, read/write CSV/Excel/JSON/Parquet, inspection, loc/iloc/query, filtering, sorting, new columns, vectorized ops vs apply/map, dtypes, categoricals.
- **25. pandas advanced:** groupby with agg/transform/filter, pivot_table, melt, stack/unstack, merge/join/concat, MultiIndex, rolling/expanding/ewm, `.str` and `.dt` accessors, method chaining, memory optimization.
- **26. Data cleaning:** missing values (detect, drop, impute), duplicates, type fixes, outliers (IQR, z-score), messy text, date parsing, validation checks.
- **27. Exploratory data analysis:** univariate, bivariate and multivariate analysis, correlation, distributions, an EDA checklist, writing findings.
- **28. Visualization:** Matplotlib (figure/axes API, subplots, styling, annotations, saving), Seaborn (distribution, categorical, relational, regression, heatmap, pairplot, FacetGrid), Plotly Express. A chart-choice guide.
- **29. Statistics and probability:** descriptive statistics, distributions (scipy.stats), sampling, central limit theorem, confidence intervals, hypothesis tests (t-tests, chi-square, ANOVA, Mann-Whitney), p-values, effect size, power, A/B testing, bootstrap, correlation vs causation, statsmodels OLS.
- **30. SQL for data analysis:** SQLite and DuckDB from Python, SELECT, WHERE, GROUP BY, JOINs, CTEs, window functions, pandas ↔ SQL.
- **31. Polars:** expressions, lazy API, group_by, joins, Polars vs pandas.

### Part 5 — Machine learning

- **32. Math for ML:** vectors, matrices, dot products, norms, derivatives, gradients, gradient descent from scratch in NumPy, probability for ML. Write formulas in KaTeX. Pair every formula with code.
- **33. Feature engineering:** scaling, encoding (one-hot, ordinal, target), binning, polynomial and interaction features, date features, feature selection (filter, wrapper, embedded), data leakage.
- **34. scikit-learn workflow:** the estimator API, train/test split, Pipeline, ColumnTransformer, custom transformers (rebuild `minilearn`), cross-validation, joblib persistence.
- **35. Regression:** linear regression (from scratch and with scikit-learn), Ridge, Lasso, ElasticNet, polynomial regression, KNN, decision trees, random forest, gradient boosting, metrics (MAE, MSE, RMSE, R², MAPE), residual analysis.
- **36. Classification:** logistic regression, KNN, naive Bayes, SVM, decision trees, random forest, HistGradientBoosting, XGBoost, LightGBM, metrics (accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, log loss), thresholds, calibration, multiclass.
- **37. Model evaluation and tuning:** bias-variance, over- and underfitting, learning and validation curves, k-fold/stratified/group/time-series CV, GridSearchCV, RandomizedSearchCV, Optuna, imbalanced data (class weights, imbalanced-learn), nested CV.
- **38. Ensembles:** bagging, boosting, voting, stacking, comparison.
- **39. Unsupervised learning:** k-means (elbow, silhouette), hierarchical clustering, DBSCAN, Gaussian mixtures, PCA, t-SNE, UMAP, anomaly detection (Isolation Forest, LOF).
- **40. Time series:** datetime index, resampling, decomposition, stationarity (ADF), autocorrelation, lag features, ARIMA/SARIMA, ML forecasting with lag features, time-series CV, forecast metrics.
- **41. NLP fundamentals:** text cleaning, tokenization, bag of words, TF-IDF, n-grams, text classification, sentiment analysis, topic modeling (LDA, NMF), an introduction to embeddings.
- **42. Deep learning with PyTorch (CPU only):** tensors, autograd, `nn.Module`, the training loop, an MLP for tabular data, a CNN on digits, dropout, weight decay, early stopping, saving models.
- **43. Interpretability:** coefficients, feature importance, permutation importance, partial dependence, SHAP.
- **44. ML in production basics:** reproducibility, project structure, model persistence, a FastAPI prediction endpoint (tested with `TestClient`), pydantic input validation, data drift concepts, MLflow experiment tracking.

### Part 6 — Capstones

Each capstone has a brief, a dataset, milestones, a grading rubric and a reference solution in collapsible blocks.

1. **Python CLI tool:** an OOP, tested command-line data-report generator (argparse, pathlib, dataclasses, logging, pytest).
2. **Sales analysis:** cleaning → EDA → charts → written findings.
3. **House price regression:** full pipeline, tuning, residual analysis.
4. **Customer churn classification:** imbalanced data, threshold choice, SHAP.
5. **Customer segmentation:** clustering + PCA + business interpretation.
6. **Demand forecasting:** classical vs ML models.
7. **Review sentiment:** TF-IDF baseline vs a PyTorch model.
8. **Deployment:** serve the churn model with FastAPI, with tests.

The home page defines three learning paths, each an ordered list of modules: **Python developer**, **Data analyst** and **ML engineer**.

## Lesson page template (`index.mdx`)

1. Frontmatter: `title`, `description`, `sidebar.order`.
2. What you will learn (3–6 bullets) and prerequisites (linked).
3. Concepts: one short section per concept. Explain why before how. Add a table, a Mermaid diagram or a KaTeX formula where it helps.
4. Worked examples (at least 5). Each example has:
   - **Goal:** one sentence and the real-world scenario.
   - **Steps:** each step is an H4 (`#### Step 2 — Group sales by region`), then one small code block, then its real output block, then 1–3 sentences on what happened and why.
   - **Common mistakes** for this example.
5. Pitfalls table: mistake → symptom → fix.
6. Where this is used beyond data science (2–4 bullets).
7. Summary: key takeaways.
8. Self-check questions (at least 8). Each answer is in a `<details>` block.
9. `<ModuleProgress>` with items: lesson read, examples run, exercises done, project done.
10. Links to the exercises, the mini-project, the module cheat sheet and the next module.

## Exercises page (`exercises.mdx`)

- At least 25 exercises in three tiers:
  - **Warm-up** (8+): one concept, 5–10 lines.
  - **Core** (12+): combine 2–4 concepts on a realistic dataset.
  - **Challenge** (5+): multi-step, real-world scenarios.
- Mix these types: write the code, predict the output, fix the bug, refactor (loop → vectorized, procedural → OOP), interpret a result, choose a method and justify it.
- Each exercise is an H3, for example `### M24-C07 · Revenue by region`, with a `<Badge>` for its tier. It contains:
  - the task and the input data;
  - the expected output (a `text title="Expected output"` block, exactly equal to the solution's real output) or acceptance criteria;
  - a starter code block with TODOs, marked `norun`;
  - 1–3 progressive hints, each in its own `<details>`;
  - the solution in `<details>`: runnable code that ends with `assert` checks, its real output, a step-by-step explanation, and an alternative approach where one exists.

## Mini-project page (`project.mdx`)

Brief, dataset, requirements, step plan, rubric, stretch goals and a reference solution in `<details>`.

## Master cheat sheet (`cheatsheet/`)

Make it very solid, dense and useful beyond data science. Write one page per topic:

- **Python (general-purpose):** syntax and types; strings and f-string format specs; collections and comprehensions; functions, scope and closures; iterators, generators and itertools; decorators and context managers; errors and debugging; files, paths and formats; standard library quick reference; regex; type hints; pytest; performance and concurrency; tooling (uv, venv, pip, pyproject, ruff, mypy); idioms and gotchas.
- **OOP:** classes; inheritance; ABC vs Protocol; a full dunder-method table (method → triggered by → example); dataclass vs NamedTuple vs dict vs class; enums; design patterns in Python.
- **Data:** NumPy, pandas, Polars, Matplotlib, Seaborn, Plotly, SciPy stats, statsmodels, SQL/DuckDB.
- **ML:** scikit-learn API, preprocessing, models, metrics, CV and tuning, XGBoost/LightGBM, unsupervised learning, time series, NLP, PyTorch, interpretability, deployment.
- **Decision guides:** which data structure; which chart; which statistical test; which algorithm (strengths, weaknesses, needs scaling or not, key hyperparameters); which metric; which CV strategy; pandas vs Polars vs SQL.
- **ML workflow:** a numbered checklist and a Mermaid flowchart.
- **Printable all-in-one page** with print styles (no sidebar, compact code).

Format rules:

- Tables and compact code blocks with one-line comments.
- An "I want to… → use…" lookup table on every page.
- A gotchas section on every page.
- Every runnable snippet passes `verify_docs.py`.

## Code and data rules

- Every code block runs as written on Python 3.12+. Never invent output. The verifier checks it.
- Script style: show values with `print()`, not bare expressions. Set pandas display options in a setup block so output is stable and at most 100 characters wide.
- Reproducible: `np.random.default_rng(42)`, `random_state=42`, `torch.manual_seed(42)`.
- Offline: use scikit-learn bundled datasets (iris, wine, breast_cancer, diabetes, digits), `sklearn.datasets.make_*`, and realistic synthetic datasets from `python/make_data.py`: sales, customers/churn, houses, web traffic time series, product reviews, sensor readings and API JSON fixtures. Reuse the same datasets across modules.
- Code reads data with relative paths such as `data/sales.csv`. The "Get the data" page tells learners to download `course-data.zip` into their project folder.
- Modern APIs only. No deprecated calls. No warnings in any output.
- PEP 8 and ruff-clean. Use type hints from Part 2 onward where they help the reader.
- Each page runs in under 60 seconds on a laptop CPU (small data, few epochs).

## The verifier (`python/verify_docs.py`)

Build it first, with pytest tests, before you write content. It:

- Parses every MDX page and finds fenced code blocks in document order, including blocks inside `<details>` and other components.
- Runs the `python` blocks of a page in order, in one fresh namespace, in a subprocess. The working directory makes `data/` resolve to `public/data/`. `MPLBACKEND=Agg` is set.
- Compares each block's stdout with the next `text title="Output"` block, after stripping trailing whitespace. A mismatch is a failure. A block that prints nothing has no output block.
- Supports these meta flags:
  - `norun`: do not run (starter code, network code, pseudo-code).
  - `raises=ExceptionName`: the block must raise that exception. Its output block shows the last traceback line. Use this to teach errors.
  - `setup`: on exercise, checkpoint and project pages, runs before each exercise.
  - `file=python/snippets/x.py`: run that file as a real script instead, and check that the block content equals the file. Use this for multiprocessing, `__main__` demos and CLIs.
- On exercise, checkpoint and project pages, runs each H3 section in a fresh namespace after the `setup` block.
- Patches `plt.show()` to save the figure to `public/generated/<page-slug>/fig-NN.png`. Patches Plotly `fig.show()` to write `plotly-NN.html` there (with `include_plotlyjs="cdn"`). The page shows each one directly after its code block with `<Figure>` or `<PlotlyEmbed>`.
- Checks that every "Expected output" block equals its solution's output.
- Supports `--page <path>` and `--module NN`. Prints a pass/fail summary. Exits non-zero on any failure.

Confirm that Expressive Code does not display the custom meta flags. If it does, strip them with a small remark plugin.

## The content audit (`python/audit_content.py`)

It fails when any module:

- lacks one of its 4 pages;
- has fewer worked examples, exercises (per tier) or self-check questions than the Settings require;
- has an exercise without a hint, an expected output or a solution;
- contains "TODO" outside `norun` starter blocks, "lorem", "coming soon" or an empty section.

It also checks each Part's checkpoint page and each capstone. It prints a table of counts per module.

## Writing style

- Plain English. Short sentences. One idea per sentence.
- Define every new term on first use. Add it to the glossary.
- Intuition first, then code, then math only where it adds understanding.
- Consistent names, tone and datasets across modules.
- No filler. No motivational fluff.

## MDX rules

- Escape `{`, `}` and `<` in prose, or put them in inline code.
- Put a blank line before and after every fenced code block inside JSX components and `<details>`.
- Every page has frontmatter `title` and `description`. Use `sidebar.order` to keep modules in order.

## Build process

1. **Scaffold:** Astro + Starlight, integrations, themes, `custom.css` (with print styles), the three custom components, and sidebar groups for Start here, Parts 1–6, Cheat sheet and Glossary.
2. **Python pipeline:** `.venv`, pinned requirements, `make_data.py` (writes `public/data/` and `course-data.zip`), `verify_docs.py` and `audit_content.py` with tests. Prove the pipeline on one sample page: highlighted code, a passing output check, a saved figure, a KaTeX formula and a Mermaid diagram must all work in `npm run build`. Then delete the sample page.
3. **Start here pages** and the home page.
4. **Module 01:** write it in full. It is the style reference for all other modules. Make it excellent. Check it against every rule in this prompt.
5. **All other modules, in order.** If you can run subagents, build modules in parallel batches. Give each subagent this full prompt, the path to module 01 as the style reference, and its list of modules. Have a separate reviewer subagent check each module against the templates and rules. Fix every finding. After each module, run `verify_docs.py --module NN` and `audit_content.py`. Fix all failures before you mark the module done in `PROGRESS.md`.
6. **Part checkpoints**, the master cheat sheet and the glossary.
7. **Capstones.**
8. **Quality gates.**

## Quality gates (all must pass before you finish)

1. `python python/verify_docs.py` → 0 failures.
2. `python python/audit_content.py` → 0 failures.
3. `pytest python/tests` and `ruff check python/` → pass.
4. `npm run build` → 0 errors and 0 broken links. `npx astro check` → 0 errors.
5. **Visual check:** if you have a browser tool, run `npm run preview`. Open the home page, one lesson, one exercises page and one cheat sheet page. Check each in light mode, dark mode and at phone width. Code highlighting, copy buttons, math, diagrams, figures and `<details>` blocks must render correctly.

## Final report

Print:

- the modules built;
- per module: worked examples, exercises per tier and self-check questions;
- verifier, audit, test and build results;
- the decisions from `DECISIONS.md`;
- known gaps (there should be none).
