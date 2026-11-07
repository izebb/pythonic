"""Pick the best of several models that follow the Regressor protocol."""

from collections.abc import Callable, Sequence
from typing import Self

from models import (
    Features,
    MeanRegressor,
    PricePerSqftRegressor,
    Regressor,
    load_houses,
    mae,
)

type Metric = Callable[[Sequence[float], Sequence[float]], float]


class LinearSqftRegressor:
    """Least-squares line on the first feature: price = slope * sqft + intercept."""

    def __init__(self) -> None:
        self.slope_ = 0.0
        self.intercept_ = 0.0

    def fit(self, X: Features, y: Sequence[float]) -> Self:
        xs = [row[0] for row in X]
        x_mean, y_mean = sum(xs) / len(xs), sum(y) / len(y)
        cov = sum((a - x_mean) * (b - y_mean) for a, b in zip(xs, y, strict=True))
        var = sum((a - x_mean) ** 2 for a in xs)
        self.slope_ = cov / var
        self.intercept_ = y_mean - self.slope_ * x_mean
        return self

    def predict(self, X: Features) -> list[float]:
        return [self.slope_ * row[0] + self.intercept_ for row in X]


def select_best(
    models: dict[str, Regressor],
    X: Features,
    y: Sequence[float],
    n_train: int,
    metric: Metric = mae,
) -> tuple[str, dict[str, float]]:
    """Fit every model on the first n_train rows; lower metric is better."""
    scores: dict[str, float] = {}
    for name, model in models.items():
        model.fit(X[:n_train], y[:n_train])
        scores[name] = metric(y[n_train:], model.predict(X[n_train:]))
    best = min(scores, key=lambda name: scores[name])
    return best, scores


X, y = load_houses("data/houses.csv")
candidates: dict[str, Regressor] = {
    "mean": MeanRegressor(),
    "per_sqft": PricePerSqftRegressor(),
    "linear": LinearSqftRegressor(),
}
best, scores = select_best(candidates, X, y, n_train=2400)
for name, value in sorted(scores.items(), key=lambda item: item[1]):
    print(f"{name:<9} MAE {value:>10,.0f}")
print("Best:", best)

assert best == min(scores, key=lambda name: scores[name])
assert isinstance(LinearSqftRegressor(), Regressor)
