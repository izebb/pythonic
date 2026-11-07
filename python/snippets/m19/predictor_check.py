"""mypy checks that each model matches the Predictor protocol."""

from statistics import median
from typing import Protocol


class Predictor(Protocol):
    def predict(self, X: list[list[float]]) -> list[float]: ...


class MedianModel:
    def __init__(self, y: list[float]) -> None:
        self.median_ = median(y)

    def predict(self, X: list[list[float]]) -> list[float]:
        return [self.median_ for _ in X]


class RowModel:
    """Predicts one row at a time: the wrong shape for Predictor."""

    def predict(self, row: list[float]) -> float:
        return 400_000.0


def first_prediction(model: Predictor, X: list[list[float]]) -> float:
    return model.predict(X)[0]


X = [[1200.0], [2400.0]]
print(first_prediction(MedianModel([250_000.0, 410_000.0, 376_000.0]), X))
print(first_prediction(RowModel(), X))
