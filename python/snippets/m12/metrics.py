"""Regression metrics that a caller picks by name."""

from collections.abc import Callable, Sequence
from math import sqrt
from typing import Literal

type Metric = Callable[[Sequence[float], Sequence[float]], float]
type MetricName = Literal["mae", "rmse", "r2"]


def mae(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    """Mean absolute error."""
    errors = [abs(t - p) for t, p in zip(y_true, y_pred, strict=True)]
    return sum(errors) / len(errors)


def rmse(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    """Root mean squared error."""
    squared = [(t - p) ** 2 for t, p in zip(y_true, y_pred, strict=True)]
    return sqrt(sum(squared) / len(squared))


def r2(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    """Coefficient of determination: 1 minus the share of unexplained variance."""
    mean_true = sum(y_true) / len(y_true)
    ss_res = sum((t - p) ** 2 for t, p in zip(y_true, y_pred, strict=True))
    ss_tot = sum((t - mean_true) ** 2 for t in y_true)
    return 1 - ss_res / ss_tot


METRICS: dict[MetricName, Metric] = {"mae": mae, "rmse": rmse, "r2": r2}


def score(
    y_true: Sequence[float], y_pred: Sequence[float], metric: MetricName = "mae"
) -> float:
    """Return the chosen metric, rounded to 3 decimals."""
    return round(METRICS[metric](y_true, y_pred), 3)


if __name__ == "__main__":
    prices = [1097500, 486500, 223000, 431000, 626500]  # houses H0001..H0005
    predicted = [905000, 512000, 260000, 398000, 701000]
    for name in METRICS:
        print(name, score(prices, predicted, name))
