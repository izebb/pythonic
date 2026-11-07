"""KNNClassifier: majority vote of the k nearest training rows."""

from collections import Counter
from typing import Any, NamedTuple

from minilearn.base import BaseEstimator, ClassifierMixin, Rows, check_is_fitted
from minilearn.distances import Distance, DistanceFunc, Row, get_distance
from minilearn.registry import register


class Neighbor(NamedTuple):
    index: int  # row number in the training data
    distance: float
    label: Any


@register("knn")
class KNNClassifier(ClassifierMixin, BaseEstimator):
    """Majority vote of the k nearest training rows, with a distance strategy."""

    def __init__(
        self,
        n_neighbors: int = 5,
        distance: Distance | str | DistanceFunc = Distance.EUCLIDEAN,
    ) -> None:
        self.n_neighbors = n_neighbors
        self.distance = distance  # stored unchanged; resolved in fit()

    def _fit(self, X: Rows, y: list[Any]) -> None:
        if self.n_neighbors < 1:
            raise ValueError(f"n_neighbors must be >= 1, got {self.n_neighbors}")
        self.distance_ = get_distance(self.distance)  # the strategy
        self.X_train_ = X
        self.y_train_ = y
        self.classes_ = sorted(set(y))

    def kneighbors(self, row: Row) -> list[Neighbor]:
        check_is_fitted(self)
        pairs = zip(self.X_train_, self.y_train_, strict=True)
        found = [
            Neighbor(i, self.distance_(row, x), label)
            for i, (x, label) in enumerate(pairs)
        ]
        found.sort(key=lambda n: (n.distance, n.index))  # ties: lower row number
        return found[: self.n_neighbors]

    def _predict(self, X: Rows) -> list[Any]:
        predictions = []
        for row in X:
            votes = Counter(n.label for n in self.kneighbors(row))
            predictions.append(max(self.classes_, key=lambda label: votes[label]))
        return predictions
