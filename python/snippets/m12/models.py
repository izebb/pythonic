"""Any object with fit() and predict() can be evaluated: a Protocol."""

import csv
from collections.abc import Sequence
from statistics import mean, median
from typing import Protocol, Self, runtime_checkable

type Features = Sequence[Sequence[float]]


@runtime_checkable
class Regressor(Protocol):
    def fit(self, X: Features, y: Sequence[float]) -> Self: ...
    def predict(self, X: Features) -> list[float]: ...


class MeanRegressor:
    """Predict the mean training price for every house."""

    def __init__(self) -> None:
        self.mean_ = 0.0

    def fit(self, X: Features, y: Sequence[float]) -> Self:
        self.mean_ = mean(y)
        return self

    def predict(self, X: Features) -> list[float]:
        return [self.mean_ for _ in X]


class PricePerSqftRegressor:
    """Predict size times the median price per square foot."""

    def __init__(self) -> None:
        self.rate_ = 0.0

    def fit(self, X: Features, y: Sequence[float]) -> Self:
        self.rate_ = median(price / row[0] for row, price in zip(X, y, strict=True))
        return self

    def predict(self, X: Features) -> list[float]:
        return [row[0] * self.rate_ for row in X]


def mae(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    return sum(abs(t - p) for t, p in zip(y_true, y_pred, strict=True)) / len(y_true)


def evaluate(model: Regressor, X: Features, y: Sequence[float], n_train: int) -> float:
    """Fit on the first n_train rows and return the MAE on the rest."""
    model.fit(X[:n_train], y[:n_train])
    return mae(y[n_train:], model.predict(X[n_train:]))


def load_houses(path: str) -> tuple[list[list[float]], list[float]]:
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    X = [[float(row["sqft"])] for row in rows]
    y = [float(row["price"]) for row in rows]
    return X, y


if __name__ == "__main__":
    X, y = load_houses("data/houses.csv")
    for model in (MeanRegressor(), PricePerSqftRegressor()):
        print(f"{type(model).__name__:<22} MAE {evaluate(model, X, y, 2400):>10,.0f}")
