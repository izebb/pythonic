"""Train, compare and save a house price pipeline.

Run from the project folder: python train_house_model.py
Writes output/house_price_model.joblib and output/house_price_model.json.
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from house_features import AGE_INPUTS, CATEGORICAL, FEATURES, NUMERIC, AgeAtSale

OUTPUT = Path("output")
SCORING = {"r2": "r2", "rmse": "neg_root_mean_squared_error"}


def build_preprocessing() -> ColumnTransformer:
    return ColumnTransformer(
        [
            ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
             NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
             CATEGORICAL),
            ("age", make_pipeline(AgeAtSale(), StandardScaler()), AGE_INPUTS),
        ],
        verbose_feature_names_out=False,
    )


def candidates() -> dict[str, Pipeline]:
    log_linear = TransformedTargetRegressor(
        regressor=LinearRegression(), func=np.log, inverse_func=np.exp
    )
    return {
        "median baseline": Pipeline([("prep", build_preprocessing()),
                                     ("model", DummyRegressor(strategy="median"))]),
        "linear": Pipeline([("prep", build_preprocessing()),
                            ("model", LinearRegression())]),
        "linear, log target": Pipeline([("prep", build_preprocessing()),
                                        ("model", log_linear)]),
    }


def main() -> None:
    houses = pd.read_csv("data/houses.csv")
    X, y = houses[FEATURES], houses["price"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    print(f"{'model':<20} {'CV R²':^15} {'CV RMSE (USD)':^22}")
    cv_rmse = {}
    for name, pipe in candidates().items():
        res = cross_validate(pipe, X_train, y_train, cv=cv, scoring=SCORING)
        r2, rmse = res["test_r2"], -res["test_rmse"]
        cv_rmse[name] = rmse.mean()
        print(f"{name:<20} {r2.mean():>7.3f} ± {r2.std():.3f} "
              f"{rmse.mean():>11,.0f} ± {rmse.std():,.0f}")

    best_name = min(cv_rmse, key=cv_rmse.get)
    best = candidates()[best_name].fit(X_train, y_train)
    pred = best.predict(X_test)
    test_r2 = r2_score(y_test, pred)
    test_rmse = root_mean_squared_error(y_test, pred)
    print(f"chosen: {best_name}")
    print(f"test R² {test_r2:.3f}, test RMSE {test_rmse:,.0f}")

    OUTPUT.mkdir(exist_ok=True)
    joblib.dump(best, OUTPUT / "house_price_model.joblib")
    metadata = {
        "model": best_name,
        "sklearn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "features": FEATURES,
        "cv_rmse": round(float(cv_rmse[best_name]), 1),
        "test_r2": round(float(test_r2), 4),
        "test_rmse": round(float(test_rmse), 1),
        "n_train": len(X_train),
    }
    (OUTPUT / "house_price_model.json").write_text(json.dumps(metadata, indent=2))
    print(f"saved {OUTPUT / 'house_price_model.joblib'} and its metadata")


if __name__ == "__main__":
    main()
