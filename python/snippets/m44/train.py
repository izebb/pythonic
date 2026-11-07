"""Train the churn model and save it with its metadata.

Run from the project folder: python train.py
Writes models/churn_model.joblib (the pipeline and its metadata) and
models/churn_model.json (the metadata and the SHA-256 of the bundle).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from churn_model import FEATURES, TARGET, build_pipeline, file_sha256, save_bundle

SEED = 42
DATA = Path("data/customers.csv")
MODEL = Path("models/churn_model.joblib")
MODEL_VERSION = "1.0.0"
TRAINED_AT = "2025-01-06"  # fixed for the course; real code: date.today().isoformat()
THRESHOLD = 0.35  # flag a customer when the churn probability is at least this


def main() -> None:
    customers = pd.read_csv(DATA)
    X, y = customers[FEATURES], customers[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=SEED
    )
    pipeline = build_pipeline(C=1.0)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_auc = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="roc_auc")
    pipeline.fit(X_train, y_train)
    test_auc = roc_auc_score(y_test, pipeline.predict_proba(X_test)[:, 1])

    metadata = {
        "model_name": "churn-logreg",
        "model_version": MODEL_VERSION,
        "trained_at": TRAINED_AT,
        "data_file": DATA.name,
        "data_sha256": file_sha256(DATA),
        "n_train": len(X_train),
        "seed": SEED,
        "sklearn_version": sklearn.__version__,
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "features": FEATURES,
        "threshold": THRESHOLD,
        "metrics": {
            "cv_roc_auc_mean": round(float(cv_auc.mean()), 4),
            "cv_roc_auc_std": round(float(cv_auc.std()), 4),
            "test_roc_auc": round(float(test_auc), 4),
        },
    }
    save_bundle(pipeline, metadata, MODEL)
    print(f"trained on {len(X_train):,} rows, tested on {len(X_test):,}")
    print(f"CV ROC-AUC {cv_auc.mean():.3f} ± {cv_auc.std():.3f}")
    print(f"test ROC-AUC {test_auc:.3f}")
    print(f"data sha256 {metadata['data_sha256'][:12]}…")
    print(f"saved {MODEL} and {MODEL.with_suffix('.json')} (version {MODEL_VERSION})")


if __name__ == "__main__":
    main()
