"""Dataset: the features X and the target y of a supervised learning problem."""

import csv
from typing import Self


class Dataset:
    """Features X (one row per sample) and a target y (one value per sample)."""

    def __init__(self, X: list[list[float]], y: list[float], feature_names: list[str]):
        if not X:
            raise ValueError("a Dataset needs at least one sample")
        if len(X) != len(y):
            raise ValueError(f"X has {len(X)} rows but y has {len(y)} values")
        width = len(feature_names)
        for i, row in enumerate(X):
            if len(row) != width:
                raise ValueError(f"row {i} has {len(row)} values, expected {width}")
        self.X = X
        self.y = y
        self.feature_names = list(feature_names)

    @property
    def n_samples(self) -> int:
        return len(self.X)

    @property
    def n_features(self) -> int:
        return len(self.feature_names)

    @staticmethod
    def _parse(text: str, column: str, line: int) -> float | None:
        """Return the number in a CSV cell, or None for a blank cell."""
        if not text.strip():
            return None
        try:
            return float(text)
        except ValueError:
            message = f"line {line}: {column!r} is not a number: {text!r}"
            raise ValueError(message) from None

    @classmethod
    def from_csv(
        cls, path: str, target: str, features: list[str], skip_missing: bool = False
    ) -> Self:
        """Load the given feature columns and the target column of a CSV file.

        A row with a blank cell in one of these columns raises ValueError, or is
        skipped when skip_missing is True.
        """
        X: list[list[float]] = []
        y: list[float] = []
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            header = reader.fieldnames or []
            missing = [name for name in [*features, target] if name not in header]
            if missing:
                raise ValueError(f"{path}: unknown columns {missing}")
            for line, row in enumerate(reader, start=2):  # line 1 is the header
                values = [cls._parse(row[name], name, line) for name in features]
                label = cls._parse(row[target], target, line)
                numbers = [v for v in values if v is not None]
                if label is None or len(numbers) < len(values):
                    if skip_missing:
                        continue
                    raise ValueError(f"line {line}: blank value; use skip_missing=True")
                X.append(numbers)
                y.append(label)
        return cls(X, y, features)

    def column(self, name: str) -> list[float]:
        """Return the values of one feature."""
        index = self.feature_names.index(name)
        return [row[index] for row in self.X]

    def split_at(self, n_first: int) -> tuple[Self, Self]:
        """Split into the first n_first samples and the rest, keeping the order."""
        if not 0 < n_first < self.n_samples:
            raise ValueError(f"n_first must be between 1 and {self.n_samples - 1}")
        cls = type(self)
        first = cls(self.X[:n_first], self.y[:n_first], self.feature_names)
        rest = cls(self.X[n_first:], self.y[n_first:], self.feature_names)
        return first, rest
