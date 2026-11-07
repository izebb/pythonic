"""StandardScaler: rescale each feature to mean 0 and standard deviation 1."""

import math

from minilearn.base import BaseEstimator, Rows, TransformerMixin
from minilearn.registry import register


@register("scaler")
class StandardScaler(TransformerMixin, BaseEstimator):
    """Standardize features: z = (x - mean_) / scale_, column by column."""

    def __init__(self, with_mean: bool = True, with_std: bool = True) -> None:
        self.with_mean = with_mean
        self.with_std = with_std

    def _fit(self, X: Rows, y: object = None) -> None:
        columns = list(zip(*X, strict=True))
        n = len(X)
        means = [sum(col) / n for col in columns]
        stds = [
            math.sqrt(sum((v - m) ** 2 for v in col) / n)
            for col, m in zip(columns, means, strict=True)
        ]
        self.mean_ = means if self.with_mean else [0.0] * len(columns)
        self.scale_ = [s or 1.0 for s in stds] if self.with_std else [1.0] * len(stds)

    def _transform(self, X: Rows) -> Rows:
        params = list(zip(self.mean_, self.scale_, strict=True))
        return [
            [(v - m) / s for v, (m, s) in zip(row, params, strict=True)] for row in X
        ]

    def inverse_transform(self, X: Rows) -> Rows:
        rows = self._check_input(X)
        params = list(zip(self.mean_, self.scale_, strict=True))
        return [
            [z * s + m for z, (m, s) in zip(row, params, strict=True)] for row in rows
        ]
