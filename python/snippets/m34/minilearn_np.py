"""minilearn rebuilt with NumPy on scikit-learn's base classes.

Module 22's minilearn wrote its own BaseEstimator, mixins, fit() template and
distance strategies. Here scikit-learn provides the base classes, and each
estimator writes fit() itself and calls validate_data().
"""

from collections.abc import Callable

import numpy as np
from sklearn.base import (
    BaseEstimator,
    ClassifierMixin,
    OneToOneFeatureMixin,
    TransformerMixin,
)
from sklearn.utils.multiclass import check_classification_targets
from sklearn.utils.validation import check_is_fitted, validate_data

type DistanceFunc = Callable[[np.ndarray, np.ndarray], np.ndarray]


def euclidean(rows: np.ndarray, point: np.ndarray) -> np.ndarray:
    """Distance from point to every row: the square root of the summed squares."""
    return np.sqrt(((rows - point) ** 2).sum(axis=1))


def manhattan(rows: np.ndarray, point: np.ndarray) -> np.ndarray:
    """Distance from point to every row: the sum of absolute differences."""
    return np.abs(rows - point).sum(axis=1)


DISTANCES: dict[str, DistanceFunc] = {"euclidean": euclidean, "manhattan": manhattan}


class MiniStandardScaler(OneToOneFeatureMixin, TransformerMixin, BaseEstimator):
    """Standardize each column: z = (x - mean_) / scale_."""

    def __init__(self, with_mean: bool = True, with_std: bool = True) -> None:
        self.with_mean = with_mean
        self.with_std = with_std

    def fit(self, X, y=None):
        X = validate_data(self, X, dtype=np.float64)  # sets n_features_in_
        n_cols = X.shape[1]
        self.mean_ = X.mean(axis=0) if self.with_mean else np.zeros(n_cols)
        std = X.std(axis=0)  # population std, as in minilearn
        self.scale_ = np.where(std > 0, std, 1.0) if self.with_std else np.ones(n_cols)
        return self

    def transform(self, X):
        check_is_fitted(self)
        X = validate_data(self, X, dtype=np.float64, reset=False)
        return (X - self.mean_) / self.scale_

    def inverse_transform(self, Z):
        check_is_fitted(self)
        return np.asarray(Z, dtype=np.float64) * self.scale_ + self.mean_


class MiniKNNClassifier(ClassifierMixin, BaseEstimator):
    """Predict the majority class of the k nearest training rows."""

    def __init__(
        self, n_neighbors: int = 5, distance: str | DistanceFunc = "euclidean"
    ) -> None:
        self.n_neighbors = n_neighbors
        self.distance = distance  # stored unchanged; resolved in fit()

    def fit(self, X, y):
        X, y = validate_data(self, X, y, dtype=np.float64)
        check_classification_targets(y)  # rejects a continuous y
        n_samples = X.shape[0]
        if not 1 <= self.n_neighbors <= n_samples:
            raise ValueError(
                f"need 1 <= n_neighbors <= n_samples, got n_neighbors="
                f"{self.n_neighbors}, n_samples={n_samples}"
            )
        if callable(self.distance):
            self.distance_ = self.distance  # the strategy, as in module 22
        elif self.distance in DISTANCES:
            self.distance_ = DISTANCES[self.distance]
        else:
            raise ValueError(
                f"unknown distance {self.distance!r}; "
                f"use {sorted(DISTANCES)} or a function"
            )
        self.classes_, self.y_codes_ = np.unique(y, return_inverse=True)
        self.X_train_ = X
        return self

    def predict_proba(self, X):
        check_is_fitted(self)
        X = validate_data(self, X, dtype=np.float64, reset=False)
        proba = np.empty((X.shape[0], len(self.classes_)))
        for i, row in enumerate(X):
            dist = self.distance_(self.X_train_, row)  # one distance per training row
            order = np.argsort(dist, kind="stable")  # equal distance: lower index
            votes = np.bincount(
                self.y_codes_[order[: self.n_neighbors]], minlength=len(self.classes_)
            )
            proba[i] = votes / self.n_neighbors
        return proba

    def predict(self, X):
        proba = self.predict_proba(X)  # checks fitted before classes_ is used
        return self.classes_[proba.argmax(axis=1)]  # vote ties: the smaller class
