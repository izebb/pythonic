"""LinearRegression for one feature, fitted with closed-form least squares."""

from typing import Self

from minilearn.base import NotFittedError


class LinearRegression:
    """Fit y = coef_ * x + intercept_ for a single feature x."""

    def __init__(self, fit_intercept: bool = True):
        self.fit_intercept = fit_intercept  # stored unchanged, scikit-learn style

    @staticmethod
    def _single_column(X: list[list[float]]) -> list[float]:
        for row in X:
            if len(row) != 1:
                raise ValueError(
                    f"LinearRegression supports exactly 1 feature, got {len(row)}"
                )
        return [row[0] for row in X]

    def fit(self, X: list[list[float]], y: list[float]) -> Self:
        x = self._single_column(X)
        if len(x) != len(y) or len(x) < 2:
            raise ValueError("X and y need the same length, with at least 2 samples")
        if self.fit_intercept:
            x_mean = sum(x) / len(x)
            y_mean = sum(y) / len(y)
        else:
            x_mean = y_mean = 0.0  # no intercept: the line goes through (0, 0)
        sxx = sum((xi - x_mean) ** 2 for xi in x)
        sxy = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, y, strict=True))
        if sxx == 0:
            raise ValueError("cannot fit a line: all x values are equal")
        self.coef_ = sxy / sxx
        self.intercept_ = y_mean - self.coef_ * x_mean
        return self

    def predict(self, X: list[list[float]]) -> list[float]:
        if not hasattr(self, "coef_"):
            raise NotFittedError("LinearRegression is not fitted yet; call fit() first")
        return [self.coef_ * x + self.intercept_ for x in self._single_column(X)]
