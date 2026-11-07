"""Train the churn model and save it for the prediction service.

Usage (from the project folder):  python train_churn.py [--data PATH] [--out DIR]

Writes DIR/churn_model.joblib (the fitted scikit-learn pipeline) and
DIR/metadata.json (threshold, business settings, scores and the input schema).
The pipeline takes a DataFrame with the 12 FEATURES columns and returns
P(churn) from predict_proba(X)[:, 1]. An unknown or blank category raises
ValueError: validate the inputs against metadata["categories"] first.
"""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import lightgbm
import numpy as np
import pandas as pd
import sklearn
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

CATEGORICAL = ["region", "plan", "contract", "payment_method"]
NUMERIC = [
    "age",
    "has_autopay",
    "tenure_months",
    "monthly_charges",
    "total_charges",
    "support_tickets",
    "logins_last_30d",
    "avg_session_minutes",
]
FEATURES = CATEGORICAL + NUMERIC
TARGET = "churned"
SEED = 42
MODEL_VERSION = "1.0.0"
TRAINED_AT = "2025-01-06"  # fixed for the course; real code: date.today().isoformat()

# Business settings of the retention campaign
CALL_SHARE = 0.20  # budget: 1,000 calls per month for 5,000 customers
CALL_COST = 40.0  # USD per call, offer included
SAVE_RATE = 0.30  # share of called churners who stay
MONTHS_KEPT = 6  # months of charges that a saved churner keeps paying
THRESHOLDS = np.round(np.arange(0.05, 0.951, 0.01), 2)


def build_pipeline() -> Pipeline:
    """Return the unfitted pipeline: ordinal codes plus a small LightGBM.

    The encoder raises ValueError for a category it did not see in training.
    """
    prep = ColumnTransformer(
        [("cat", OrdinalEncoder(handle_unknown="error"), CATEGORICAL)],
        remainder="passthrough",
        verbose_feature_names_out=False,
    ).set_output(transform="pandas")
    model = LGBMClassifier(
        n_estimators=150,
        learning_rate=0.03,
        num_leaves=8,
        min_child_samples=40,
        random_state=SEED,
        verbose=-1,
    )
    return Pipeline([("prep", prep), ("model", model)])


def expected_profit(
    y_true: np.ndarray, scores: np.ndarray, threshold: float, value_saved: float
) -> tuple[float, int]:
    """Return (expected profit in USD, calls) for one threshold, within budget."""
    y_true, scores = np.asarray(y_true), np.asarray(scores)
    order = np.argsort(-scores, kind="stable")
    n_calls = min(int((scores >= threshold).sum()), int(CALL_SHARE * len(scores)))
    saved = SAVE_RATE * y_true[order[:n_calls]].sum()
    return float(saved * value_saved - CALL_COST * n_calls), n_calls


def choose_threshold(
    y_true: np.ndarray, scores: np.ndarray, value_saved: float
) -> float:
    """Return the threshold with the highest expected profit (highest on ties)."""
    profits = [expected_profit(y_true, scores, t, value_saved)[0] for t in THRESHOLDS]
    return float(THRESHOLDS[len(profits) - 1 - int(np.argmax(profits[::-1]))])


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data", type=Path, default=Path("data/customers.csv"))
    parser.add_argument("--out", type=Path, default=Path("models"))
    args = parser.parse_args()

    customers = pd.read_csv(args.data)
    X, y = customers[FEATURES], customers[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=SEED
    )
    X_fit, X_val, y_fit, y_val = train_test_split(
        X_train, y_train, test_size=0.25, stratify=y_train, random_state=SEED
    )
    churner_charges = X_train.loc[y_train == 1, "monthly_charges"]
    value_saved = MONTHS_KEPT * float(churner_charges.mean())
    threshold = round(CALL_COST / (SAVE_RATE * value_saved), 3)  # break-even

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_res = cross_validate(
        build_pipeline(),
        X_train,
        y_train,
        cv=cv,
        scoring={"roc_auc": "roc_auc", "pr_auc": "average_precision"},
    )
    # Diagnostic only: calibration and the empirical best threshold on validation
    p_val = build_pipeline().fit(X_fit, y_fit).predict_proba(X_val)[:, 1]
    val_best = choose_threshold(y_val, p_val, value_saved)

    pipeline = build_pipeline().fit(X_train, y_train)  # the shipped model
    p_test = pipeline.predict_proba(X_test)[:, 1]
    profit, n_calls = expected_profit(y_test, p_test, threshold, value_saved)
    encoder = pipeline["prep"].named_transformers_["cat"]

    metadata = {
        "model_name": "churn-lgbm",
        "model_version": MODEL_VERSION,
        "trained_at": TRAINED_AT,
        "data_file": args.data.name,
        "data_sha256": file_sha256(args.data),
        "n_train": len(X_train),
        "sklearn_version": sklearn.__version__,
        "lightgbm_version": lightgbm.__version__,
        "features": FEATURES,
        "categories": {
            c: cats.tolist()
            for c, cats in zip(CATEGORICAL, encoder.categories_, strict=True)
        },
        "numeric_ranges": {
            c: [float(X_train[c].min()), float(X_train[c].max())] for c in NUMERIC
        },
        "output": (
            "predict_proba(X)[:, 1] = P(churn within the month after the "
            "feature snapshot); assumes the features precede the churn window"
        ),
        "threshold": threshold,
        "threshold_rule": "break-even: call_cost_usd / (save_rate * value_saved_usd)",
        "business": {
            "call_share": CALL_SHARE,
            "call_cost_usd": CALL_COST,
            "save_rate": SAVE_RATE,
            "value_saved_usd": round(value_saved, 2),
        },
        "metrics": {
            "cv_roc_auc": round(float(cv_res["test_roc_auc"].mean()), 4),
            "cv_pr_auc": round(float(cv_res["test_pr_auc"].mean()), 4),
            "val_brier": round(float(brier_score_loss(y_val, p_val)), 4),
            "val_best_threshold": val_best,
            "test_roc_auc": round(float(roc_auc_score(y_test, p_test)), 4),
            "test_pr_auc": round(float(average_precision_score(y_test, p_test)), 4),
            "test_brier": round(float(brier_score_loss(y_test, p_test)), 4),
            "test_profit_per_1000_usd": round(1000 * profit / len(y_test), 2),
        },
    }
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, args.out / "churn_model.joblib")
    (args.out / "metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    print(f"train {len(X_train):,} (fit {len(X_fit):,} + validation {len(X_val):,})")
    print(
        f"CV ROC-AUC {metadata['metrics']['cv_roc_auc']:.3f}, "
        f"PR-AUC {metadata['metrics']['cv_pr_auc']:.3f}"
    )
    print(f"threshold {threshold:.3f} (break-even); validation best {val_best:.2f}")
    print(
        f"test: {n_calls} calls, USD {1000 * profit / len(y_test):,.0f} "
        "expected profit per 1,000 customers"
    )
    print(f"saved {args.out / 'churn_model.joblib'} and {args.out / 'metadata.json'}")


if __name__ == "__main__":
    main()
