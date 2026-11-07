"""StandardScaler: rescale each feature to mean 0 and standard deviation 1."""

from typing import Self

from minilearn.base import NotFittedError


class StandardScaler:
    """Standardize features: z = (x - mean_) / scale_, column by column."""

    def fit(self, X: list[list[float]]) -> Self:
        if not X:
            raise ValueError("cannot fit on an empty X")
        n = len(X)
        columns = list(zip(*X, strict=True))  # one tuple per feature
        self.mean_ = [sum(col) / n for col in columns]
        self.scale_ = [
            self._population_std(col, mean)
            for col, mean in zip(columns, self.mean_, strict=True)
        ]
        self.n_features_in_ = len(columns)
        return self

    def transform(self, X: list[list[float]]) -> list[list[float]]:
        self._check(X)
        params = list(zip(self.mean_, self.scale_, strict=True))
        return [
            [(v - m) / s for v, (m, s) in zip(row, params, strict=True)] for row in X
        ]

    def inverse_transform(self, Z: list[list[float]]) -> list[list[float]]:
        self._check(Z)
        params = list(zip(self.mean_, self.scale_, strict=True))
        return [[z * s + m for z, (m, s) in zip(row, params, strict=True)] for row in Z]

    @staticmethod
    def _population_std(values: tuple[float, ...], mean: float) -> float:
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        std = variance**0.5
        return std if std > 0 else 1.0  # a constant column stays unchanged

    def _check(self, X: list[list[float]]) -> None:
        if not hasattr(self, "mean_"):
            raise NotFittedError("StandardScaler is not fitted yet; call fit() first")
        for row in X:
            if len(row) != self.n_features_in_:
                raise ValueError(
                    f"X has {len(row)} features, but the scaler was fitted "
                    f"with {self.n_features_in_}"
                )
