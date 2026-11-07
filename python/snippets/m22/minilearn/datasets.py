"""Dataset (modules 18 and 20) and the default CSV reader that callers can replace.

New in module 22: from_records() holds the parsing, and from_csv() takes the
reader as an injected keyword argument, so a test can pass records in memory.
"""

import csv
from collections.abc import Callable, Iterator
from typing import Any, Self

type Records = list[dict[str, str]]


def read_csv_records(path: str) -> Records:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Dataset:
    """Features X (one row per sample) and a target y (one value per sample)."""

    def __init__(self, X: list[list[float]], y: list[Any], feature_names: list[str]):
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
    def from_records(
        cls,
        records: Records,
        target: str,
        features: list[str],
        skip_missing: bool = False,
    ) -> Self:
        """Build a Dataset from dicts, such as the rows of csv.DictReader."""
        header = list(records[0]) if records else []
        missing = [name for name in [*features, target] if name not in header]
        if missing:
            raise ValueError(f"unknown columns {missing}")
        X: list[list[float]] = []
        y: list[Any] = []
        for line, row in enumerate(records, start=2):  # line 1 is the header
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

    @classmethod
    def from_csv(
        cls,
        path: str,
        target: str,
        features: list[str],
        skip_missing: bool = False,
        *,
        read: Callable[[str], Records] = read_csv_records,
    ) -> Self:
        """Load the feature and target columns of a CSV file with an injected reader."""
        return cls.from_records(read(path), target, features, skip_missing)

    def column(self, name: str) -> list[float]:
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

    def __repr__(self) -> str:
        return f"Dataset(n_samples={len(self)}, features={self.feature_names!r})"

    def __len__(self) -> int:
        return len(self.X)

    def __getitem__(self, key: int | slice | str) -> Any:
        if isinstance(key, int):  # one sample: (features, target)
            return self.X[key], self.y[key]
        if isinstance(key, slice):  # a smaller Dataset
            return type(self)(self.X[key], self.y[key], self.feature_names)
        if isinstance(key, str):  # one feature column, by name
            if key not in self.feature_names:
                raise KeyError(key)
            return self.column(key)
        kind = type(key).__name__
        raise TypeError(f"Dataset indices must be int, slice or str, not {kind}")

    def __iter__(self) -> Iterator[tuple[list[float], Any]]:
        yield from zip(self.X, self.y, strict=True)
