"""Baselines: every real model must beat them."""

from collections import Counter
from typing import Any

from minilearn.base import BaseEstimator, ClassifierMixin, RegressorMixin, Rows
from minilearn.registry import register


@register("mean")
class MeanRegressor(RegressorMixin, BaseEstimator):
    """Predict the training mean for every row."""

    def _fit(self, X: Rows, y: list[float]) -> None:
        self.mean_ = sum(y) / len(y)

    def _predict(self, X: Rows) -> list[float]:
        return [self.mean_ for _ in X]


@register("majority")
class MajorityClassifier(ClassifierMixin, BaseEstimator):
    """Predict the most common training label (the smaller one on a tie)."""

    def _fit(self, X: Rows, y: list[Any]) -> None:
        counts = Counter(y)
        top = max(counts.values())
        self.majority_ = min(label for label, n in counts.items() if n == top)

    def _predict(self, X: Rows) -> list[Any]:
        return [self.majority_ for _ in X]
