"""Split and train_test_split, unchanged from module 21."""

import random
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

type Row = Sequence[float]


@dataclass(frozen=True)
class Split:
    """The result of train_test_split: four read-only parts."""

    X_train: tuple[tuple[float, ...], ...]
    X_test: tuple[tuple[float, ...], ...]
    y_train: tuple[Any, ...]
    y_test: tuple[Any, ...]
    test_indices: tuple[int, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if len(self.X_train) != len(self.y_train):
            raise ValueError("X_train and y_train have different lengths")
        if len(self.X_test) != len(self.y_test):
            raise ValueError("X_test and y_test have different lengths")
        if not self.X_train or not self.X_test:
            raise ValueError("both parts of a split need at least one row")

    def __repr__(self) -> str:
        return f"Split(n_train={len(self.X_train)}, n_test={len(self.X_test)})"

    def __iter__(self) -> Iterator[tuple[Any, ...]]:
        yield from (self.X_train, self.X_test, self.y_train, self.y_test)


def train_test_split(
    X: Sequence[Row],
    y: Sequence[Any],
    *,
    test_size: float = 0.25,
    random_state: int | None = None,
    stratify: Sequence[Any] | None = None,
) -> Split:
    """Shuffle the rows and split them into a training part and a test part."""
    if len(X) != len(y):
        raise ValueError(f"X has {len(X)} rows but y has {len(y)}")
    if stratify is not None and len(stratify) != len(y):
        raise ValueError(f"stratify has {len(stratify)} labels but y has {len(y)}")
    if not 0 < test_size < 1:
        raise ValueError(f"test_size must be in (0, 1), got {test_size}")
    groups: dict[Any, list[int]] = {}
    for i in range(len(y)):
        key = None if stratify is None else stratify[i]
        groups.setdefault(key, []).append(i)
    rng = random.Random(random_state)
    test_idx: list[int] = []
    for key in sorted(groups, key=repr):  # a fixed order, so the seed works
        rows = groups[key]
        rng.shuffle(rows)
        test_idx.extend(rows[: round(len(rows) * test_size)])
    test_idx.sort()
    in_test = set(test_idx)
    train_idx = [i for i in range(len(y)) if i not in in_test]
    return Split(
        X_train=tuple(tuple(X[i]) for i in train_idx),
        X_test=tuple(tuple(X[i]) for i in test_idx),
        y_train=tuple(y[i] for i in train_idx),
        y_test=tuple(y[i] for i in test_idx),
        test_indices=tuple(test_idx),
    )
