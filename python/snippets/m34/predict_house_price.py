"""Load the saved house price pipeline and price new listings.

Run from the project folder after train_house_model.py:
    python predict_house_price.py
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

MODEL = Path("output/house_price_model.joblib")
METADATA = MODEL.with_suffix(".json")


def load_model():
    metadata = json.loads(METADATA.read_text())
    running = {"sklearn_version": sklearn.__version__, "numpy_version": np.__version__}
    for key, version in running.items():
        if metadata[key] != version:  # check before unpickling anything
            raise RuntimeError(
                f"model saved with {key} {metadata[key]}, running {version}: "
                "retrain or pin the environment"
            )
    return joblib.load(MODEL), metadata  # only load files you trust


def main() -> None:
    model, metadata = load_model()
    listings = pd.DataFrame(
        {
            "sqft": [1200, 2400, 3100],
            "bedrooms": [2, 4, 5],
            "bathrooms": [1.0, 2.5, 3.5],
            "lot_sqft": [4000, 8000, None],  # unknown lot size: the imputer fills it
            "garage_spaces": [0, 2, 3],
            "has_pool": [0, 0, 1],
            "condition": [3, 4, 5],
            "distance_to_center_km": [1.5, 8.0, 12.0],
            "school_rating": [6, 8, 9],
            "neighborhood": ["Downtown", "Maple Grove", "Lakeview"],
            "year_built": [1965, 2004, 2021],
            "sold_date": ["2025-03-01", "2025-03-01", "2025-03-01"],
        },
        index=["L1", "L2", "L3"],
    )
    prices = model.predict(listings[metadata["features"]])
    print(f"model: {metadata['model']} (test R² {metadata['test_r2']:.3f})")
    for listing_id, price in zip(listings.index, prices, strict=True):
        print(f"{listing_id}: {price:>12,.0f} USD")


if __name__ == "__main__":
    main()
