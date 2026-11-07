"""End-to-end minilearn run on customer churn and house prices.

Each experiment is plain data (it could live in a JSON file). The factory
builds the models by name, the builder assembles the pipeline, a callback
logs every training step, and the reader and the logger are injected.
Hyperparameters are chosen on a validation part of the training rows; the
test rows are scored once, at the end.
"""

import itertools
from collections.abc import Callable
from typing import Any

from minilearn import (
    Dataset,
    FitLogger,
    Pipeline,
    Split,
    classification_report,
    confusion_matrix,
    make_model,
    r2_score,
    read_csv_records,
    root_mean_squared_error,
    train_test_split,
)

type Log = Callable[[str], None]
type Reader = Callable[[str], list[dict[str, str]]]

EXPERIMENTS: list[dict[str, Any]] = [
    {
        "name": "churn",
        "task": "classification",
        "path": "data/customers.csv",
        "target": "churned",
        "features": ["tenure_months", "logins_last_30d"],
        "every": 4,  # every 4th customer: 1,250 rows, as in module 21
        "split": {"kind": "random", "test_size": 0.25, "random_state": 42},
        "steps": [["scale", "scaler", {}], ["model", "knn", {}]],
        "search": {"n_neighbors": [1, 5, 15], "distance": ["euclidean", "manhattan"]},
        "baseline": "majority",
    },
    {
        "name": "houses",
        "task": "regression",
        "path": "data/houses.csv",
        "target": "price",
        "features": ["sqft"],
        "every": 1,
        "split": {"kind": "time", "n_train": 2400},  # test on the newest sales
        "steps": [["scale", "scaler", {}], ["model", "linear", {}]],
        "search": {},
        "baseline": "mean",
    },
]


# --- splits: a strategy dict, one function per kind ------------------------
def random_split(data: Dataset, cfg: dict[str, Any]) -> Split:
    return train_test_split(
        data.X,
        data.y,
        test_size=cfg["test_size"],
        random_state=cfg["random_state"],
        stratify=data.y,
    )


def time_split(data: Dataset, cfg: dict[str, Any]) -> Split:
    old, new = data.split_at(cfg["n_train"])  # module 18: keeps the order
    return Split(
        X_train=tuple(map(tuple, old.X)),
        X_test=tuple(map(tuple, new.X)),
        y_train=tuple(old.y),
        y_test=tuple(new.y),
    )


SPLITS = {"random": random_split, "time": time_split}


# --- building and choosing a pipeline --------------------------------------
def build_pipeline(steps: list[list[Any]], **model_params: Any) -> Pipeline:
    builder = Pipeline.builder()
    for name, model_name, params in steps:
        if name == "model":
            params = params | model_params
        builder.add(name, make_model(model_name, **params))
    return builder.build()


def churn_f1(y_true: list[Any], y_pred: list[Any]) -> float:
    return classification_report(y_true, y_pred).classes[-1].f1  # the class 1


def choose_params(cfg: dict[str, Any], split: Split, log: Log) -> dict[str, Any]:
    """Grid search on a validation part carved out of the training part."""
    grid = cfg["search"]
    if not grid:
        return {}
    X, _, y, _ = split
    X_fit, X_val, y_fit, y_val = train_test_split(
        X, y, test_size=0.25, random_state=0, stratify=y
    )
    scores = {}
    for values in itertools.product(*grid.values()):
        params = dict(zip(grid, values, strict=True))
        pipe = build_pipeline(cfg["steps"], **params).fit(X_fit, y_fit)
        scores[tuple(values)] = churn_f1(list(y_val), pipe.predict(X_val))
    best = max(scores, key=scores.get)  # ties: the first candidate
    chosen = dict(zip(grid, best, strict=True))
    log(f"chosen on validation ({len(X_val)} rows): {chosen}, F1 {scores[best]:.3f}")
    return chosen


# --- reports: a strategy dict, one function per task -----------------------
def report_classification(
    y_true: list[Any], pred: list[Any], base: list[Any], log: Log
) -> float:
    log(f"confusion matrix (rows = true 0/1): {confusion_matrix(y_true, pred)}")
    log(str(classification_report(y_true, pred)))
    base_report = classification_report(y_true, base)
    churners = base_report.classes[-1]
    accuracy = base_report.accuracy
    log(f"baseline: accuracy {accuracy:.3f}, churn recall {churners.recall:.3f}")
    return churn_f1(y_true, pred)


def report_regression(
    y_true: list[float], pred: list[float], base: list[float], log: Log
) -> float:
    log(f"R²   {r2_score(y_true, pred):.3f}  (baseline {r2_score(y_true, base):.3f})")
    rmse = root_mean_squared_error(y_true, pred)
    rmse_base = root_mean_squared_error(y_true, base)
    log(f"RMSE {rmse:,.0f}  (baseline {rmse_base:,.0f})")
    return r2_score(y_true, pred)


REPORTS = {"classification": report_classification, "regression": report_regression}


def run_experiment(cfg: dict[str, Any], read: Reader, log: Log) -> float:
    raw = Dataset.from_csv(cfg["path"], cfg["target"], cfg["features"], read=read)
    if cfg["task"] == "classification":
        raw = Dataset(raw.X, [int(v) for v in raw.y], raw.feature_names)  # 0/1
    data = raw[:: cfg["every"]]
    split = SPLITS[cfg["split"]["kind"]](data, cfg["split"])
    log(f"== {cfg['name']} ==")
    log(f"{data!r}")
    log(f"{split!r}")

    params = choose_params(cfg, split, log)
    pipeline = build_pipeline(cfg["steps"], **params)
    pipeline.fit(split.X_train, split.y_train, callbacks=[FitLogger(log)])
    baseline = make_model(cfg["baseline"]).fit(split.X_train, split.y_train)

    y_test = list(split.y_test)
    pred = pipeline.predict(split.X_test)  # the test rows, scored once
    return REPORTS[cfg["task"]](y_test, pred, baseline.predict(split.X_test), log)


def main(
    read: Reader = read_csv_records,
    log: Log = print,
    experiments: list[dict[str, Any]] = EXPERIMENTS,
) -> dict[str, float]:
    return {cfg["name"]: run_experiment(cfg, read, log) for cfg in experiments}


if __name__ == "__main__":
    main()
