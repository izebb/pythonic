"""Distance strategies for KNNClassifier.

Module 21 put both formulas in one `match` inside Distance.between(): every new
distance meant editing that method. Here each formula is a plain function, and a
dict maps the Distance members to them (open/closed). KNNClassifier also accepts
any function of two rows.
"""

import math
from collections.abc import Callable, Sequence
from enum import StrEnum, auto

type Row = Sequence[float]
type DistanceFunc = Callable[[Row, Row], float]


def euclidean(a: Row, b: Row) -> float:
    return math.dist(a, b)


def manhattan(a: Row, b: Row) -> float:
    return sum(abs(x - y) for x, y in zip(a, b, strict=True))


class Distance(StrEnum):
    """The named distances (module 21). The values are "euclidean", "manhattan"."""

    EUCLIDEAN = auto()
    MANHATTAN = auto()

    def __repr__(self) -> str:
        return f"{type(self).__name__}.{self.name}"  # valid Python, for model reprs

    def between(self, a: Row, b: Row) -> float:
        return DISTANCES[self](a, b)  # module 21's API, now a dict lookup


DISTANCES: dict[Distance, DistanceFunc] = {
    Distance.EUCLIDEAN: euclidean,
    Distance.MANHATTAN: manhattan,
}


def get_distance(distance: Distance | str | DistanceFunc) -> DistanceFunc:
    """Accept a Distance member, its name ("manhattan") or any distance function."""
    if callable(distance):
        return distance
    try:
        return DISTANCES[Distance(distance)]
    except ValueError:
        valid = ", ".join(d.value for d in Distance)
        msg = f"unknown distance {distance!r}; use one of: {valid}"
        raise ValueError(msg) from None
