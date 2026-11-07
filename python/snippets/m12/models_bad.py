"""A model whose method name does not match the Regressor protocol."""

from collections.abc import Sequence
from statistics import median
from typing import Self

from models import Features, evaluate, load_houses


class MedianRegressor:
    def __init__(self) -> None:
        self.median_ = 0.0

    def fit(self, X: Features, y: Sequence[float]) -> Self:
        self.median_ = median(y)
        return self

    def predict_one(self, row: Sequence[float]) -> float:
        return self.median_


X, y = load_houses("data/houses.csv")
print(evaluate(MedianRegressor(), X, y, 2400))
