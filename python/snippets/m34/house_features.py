"""Custom features for the house price pipeline.

The trained pipeline stores a reference to ``house_features.AgeAtSale``.
Any script that loads the model must be able to import this module.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.utils.validation import check_is_fitted

NUMERIC = ["sqft", "bedrooms", "bathrooms", "lot_sqft", "garage_spaces", "has_pool",
           "condition", "distance_to_center_km", "school_rating"]
CATEGORICAL = ["neighborhood"]
AGE_INPUTS = ["year_built", "sold_date"]
FEATURES = NUMERIC + CATEGORICAL + AGE_INPUTS


class AgeAtSale(TransformerMixin, BaseEstimator):
    """Turn year_built and sold_date into one column: the age of the house at sale."""

    def fit(self, X: pd.DataFrame, y=None) -> "AgeAtSale":
        missing = set(AGE_INPUTS) - set(X.columns)
        if missing:
            raise ValueError(f"AgeAtSale needs the columns {sorted(missing)}")
        self.n_features_in_ = X.shape[1]
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        check_is_fitted(self)
        sold_year = pd.to_datetime(X["sold_date"]).dt.year
        age = (sold_year - X["year_built"]).clip(lower=0)
        return age.to_numpy(dtype=np.float64).reshape(-1, 1)

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        return np.array(["age_at_sale"], dtype=object)
