"""Linear models for one feature: closed-form least squares and gradient descent."""

from minilearn.base import BaseEstimator, RegressorMixin, Rows
from minilearn.registry import register


def _single_column(X: Rows, owner: str) -> list[float]:
    if len(X[0]) != 1:
        raise ValueError(f"{owner} supports exactly 1 feature, got {len(X[0])}")
    return [row[0] for row in X]


@register("linear")
class LinearRegression(RegressorMixin, BaseEstimator):
    """Fit y = coef_ * x + intercept_ for a single feature x."""

    def __init__(self, fit_intercept: bool = True) -> None:
        self.fit_intercept = fit_intercept

    def _fit(self, X: Rows, y: list[float]) -> None:
        x = _single_column(X, "LinearRegression")
        if len(x) < 2:
            raise ValueError("LinearRegression needs at least 2 samples")
        mean_x = sum(x) / len(x) if self.fit_intercept else 0.0
        mean_y = sum(y) / len(y) if self.fit_intercept else 0.0
        sxy = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y, strict=True))
        sxx = sum((a - mean_x) ** 2 for a in x)
        if sxx == 0:
            raise ValueError("cannot fit a line: all x values are equal")
        self.coef_ = sxy / sxx
        self.intercept_ = mean_y - self.coef_ * mean_x

    def _predict(self, X: Rows) -> list[float]:
        return [self.intercept_ + self.coef_ * row[0] for row in X]


@register("gd")
class GradientDescentRegressor(RegressorMixin, BaseEstimator):
    """A line fitted step by step; sends on_epoch_end to the callbacks of fit()."""

    def __init__(self, learning_rate: float = 0.1, max_epochs: int = 200) -> None:
        self.learning_rate = learning_rate
        self.max_epochs = max_epochs

    def _fit(self, X: Rows, y: list[float]) -> None:
        x = _single_column(X, "GradientDescentRegressor")
        n, lr = len(x), self.learning_rate
        self.coef_, self.intercept_ = 0.0, 0.0
        for epoch in range(1, self.max_epochs + 1):
            errors = [
                self.intercept_ + self.coef_ * a - b for a, b in zip(x, y, strict=True)
            ]
            self.coef_ -= (
                lr * 2 / n * sum(e * a for e, a in zip(errors, x, strict=True))
            )
            self.intercept_ -= lr * 2 / n * sum(errors)
            self._notify_epoch(epoch, sum(e * e for e in errors) / n)
            if self.stop_training:  # set by an observer such as EarlyStopping
                break
        self.n_epochs_ = epoch

    def _predict(self, X: Rows) -> list[float]:
        return [self.intercept_ + self.coef_ * row[0] for row in X]
