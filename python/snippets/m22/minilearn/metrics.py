"""Metrics: plain functions, because a metric keeps no state.

The functions and the report dataclasses are those of modules 18, 19 and 21.
root_mean_squared_error is new.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


def _check_lengths(y_true: Sequence[Any], y_pred: Sequence[Any]) -> None:
    if len(y_true) != len(y_pred):
        raise ValueError(f"lengths differ: {len(y_true)} vs {len(y_pred)}")
    if not y_true:
        raise ValueError("y_true is empty")


def mean_squared_error(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    _check_lengths(y_true, y_pred)
    return sum((t - p) ** 2 for t, p in zip(y_true, y_pred, strict=True)) / len(y_true)


def root_mean_squared_error(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    return math.sqrt(mean_squared_error(y_true, y_pred))


def r2_score(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    _check_lengths(y_true, y_pred)
    mean = sum(y_true) / len(y_true)
    ss_res = sum((t - p) ** 2 for t, p in zip(y_true, y_pred, strict=True))
    ss_tot = sum((t - mean) ** 2 for t in y_true)
    if ss_tot == 0:  # constant y_true: scikit-learn returns 1.0 or 0.0 here
        return 1.0 if ss_res == 0 else 0.0
    return 1 - ss_res / ss_tot


def accuracy_score(y_true: Sequence[Any], y_pred: Sequence[Any]) -> float:
    _check_lengths(y_true, y_pred)
    return sum(t == p for t, p in zip(y_true, y_pred, strict=True)) / len(y_true)


def confusion_matrix(
    y_true: Sequence[Any], y_pred: Sequence[Any], labels: Sequence[Any] | None = None
) -> list[list[int]]:
    """Rows are true classes, columns are predicted classes."""
    if labels is None:
        labels = sorted(set(y_true) | set(y_pred))
    position = {label: j for j, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for t, p in zip(y_true, y_pred, strict=True):
        matrix[position[t]][position[p]] += 1
    return matrix


@dataclass(frozen=True, slots=True)
class ClassMetrics:
    label: str
    precision: float
    recall: float
    f1: float
    support: int


@dataclass(frozen=True)
class ClassificationReport:
    classes: tuple[ClassMetrics, ...]
    accuracy: float
    macro_avg: ClassMetrics
    weighted_avg: ClassMetrics

    def __str__(self) -> str:
        def line(m: ClassMetrics) -> str:
            scores = f"{m.precision:>9.3f} {m.recall:>6.3f} {m.f1:>5.3f}"
            return f"{m.label:>12} {scores} {m.support:>7}"

        n = self.macro_avg.support
        lines = [f"{'':>12} {'precision':>9} {'recall':>6} {'f1':>5} {'support':>7}"]
        lines += [line(m) for m in self.classes]
        lines.append(f"{'accuracy':>12} {'':>9} {'':>6} {self.accuracy:>5.3f} {n:>7}")
        lines += [line(self.macro_avg), line(self.weighted_avg)]
        return "\n".join(lines)


def _safe_ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def classification_report(
    y_true: Sequence[Any], y_pred: Sequence[Any]
) -> ClassificationReport:
    labels = sorted(set(y_true) | set(y_pred))
    matrix = confusion_matrix(y_true, y_pred, labels)
    per_class = []
    for j, label in enumerate(labels):
        tp = matrix[j][j]
        precision = _safe_ratio(tp, sum(row[j] for row in matrix))  # column sum
        recall = _safe_ratio(tp, sum(matrix[j]))  # row sum
        f1 = _safe_ratio(2 * precision * recall, precision + recall)
        support = sum(matrix[j])
        per_class.append(ClassMetrics(str(label), precision, recall, f1, support))

    def average(name: str, weights: list[int]) -> ClassMetrics:
        def mean_of(attr: str) -> float:
            pairs = zip(per_class, weights, strict=True)
            return sum(getattr(m, attr) * w for m, w in pairs) / sum(weights)

        precision, recall, f1 = mean_of("precision"), mean_of("recall"), mean_of("f1")
        return ClassMetrics(name, precision, recall, f1, len(y_true))

    return ClassificationReport(
        classes=tuple(per_class),
        accuracy=accuracy_score(list(y_true), list(y_pred)),
        macro_avg=average("macro avg", [1] * len(per_class)),
        weighted_avg=average("weighted avg", [m.support for m in per_class]),
    )
