"""Package a model that Capstone 4's train_churn.py trained, for the service.

Run from the project folder, after `python train_churn.py`:
    python package_model.py [--models DIR] [--data PATH]

Adds two files to DIR:
    golden_cases.json  7 customers and the scores the trained pipeline gives them
    MANIFEST.sha256    the SHA-256 of the model, the metadata and the golden cases
Then prints the SHA-256 of the manifest itself: the release hash. Store it
outside the folder (the release record) and give it to the service as
CHURN_MODEL_SHA256.
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from churn_service.model import (
    FEATURES,
    GOLDEN_FILE,
    METADATA_FILE,
    MODEL_FILE,
    file_sha256,
    write_manifest,
)

QUANTILES = [0.05, 0.25, 0.50, 0.75, 0.95]


def golden_cases(customers: pd.DataFrame, pipeline, threshold: float) -> list[dict]:
    """Score 7 customers: 5 across the score range, the one closest to the
    threshold and the first one without total_charges."""
    scores = pipeline.predict_proba(customers[FEATURES])[:, 1]
    order = np.argsort(scores, kind="stable")
    ranks = (np.array(QUANTILES) * (len(order) - 1)).astype(int)
    picked = [int(i) for i in order[ranks]]
    picked.append(int(np.argmin(np.abs(scores - threshold))))
    picked.append(int(np.flatnonzero(customers["total_charges"].isna())[0]))
    records = customers.iloc[picked][["customer_id", *FEATURES]].to_dict("records")
    cases = []
    for record, p in zip(records, scores[picked], strict=True):
        # JSON has no NaN: a missing total_charges travels as null.
        clean = {k: None if pd.isna(v) else v for k, v in record.items()}
        cases.append(
            {
                "customer": clean,
                "churn_probability": float(p),
                "will_churn": bool(p >= threshold),
            }
        )
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description="Package a trained churn model.")
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--data", type=Path, default=Path("data/customers.csv"))
    args = parser.parse_args()

    # This script trusts the folder: train_churn.py wrote it a moment ago.
    pipeline = joblib.load(args.models / MODEL_FILE)
    metadata = json.loads((args.models / METADATA_FILE).read_text())
    cases = golden_cases(pd.read_csv(args.data), pipeline, metadata["threshold"])
    (args.models / GOLDEN_FILE).write_text(json.dumps(cases, indent=2))
    manifest = write_manifest(args.models, [MODEL_FILE, METADATA_FILE, GOLDEN_FILE])

    print(f"model {metadata['model_version']}, threshold {metadata['threshold']}")
    for case in cases:
        customer = case["customer"]
        print(
            f"  golden {customer['customer_id']}  total={customer['total_charges']}"
            f"  p={case['churn_probability']:.4f}  call={case['will_churn']}"
        )
    print(manifest.read_text().rstrip())
    print(f"release hash (CHURN_MODEL_SHA256): {file_sha256(manifest)}")


if __name__ == "__main__":
    main()
