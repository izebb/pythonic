"""Observers of training: callbacks that fit() notifies.

A callback overrides only the events it needs. The estimator does not know
what its callbacks do: it only calls them.
"""

import math
from collections.abc import Callable
from typing import Any

type Rows = list[list[float]]


def learned_attributes(estimator: object) -> list[str]:
    """Names that fit() set: they end with "_" and do not start with "__"."""
    names = vars(estimator)
    return sorted(k for k in names if k.endswith("_") and not k.startswith("__"))


class Callback:
    """Base observer. Every event does nothing until a subclass overrides it."""

    def on_fit_start(self, estimator: Any, X: Rows, y: list[Any] | None) -> None:
        """Called after the input is validated, before the estimator learns."""

    def on_epoch_end(self, estimator: Any, epoch: int, loss: float) -> None:
        """Called by iterative estimators after each pass over the data."""

    def on_fit_end(self, estimator: Any) -> None:
        """Called after the estimator has learned."""


class FitLogger(Callback):
    """Write one line per event to an injected log function (print by default).

    Fits inside fits (the steps of a Pipeline) are indented one level deeper.
    """

    def __init__(self, log: Callable[[str], None] = print) -> None:
        self.log = log
        self.depth = 0

    def on_fit_start(self, estimator: Any, X: Rows, y: list[Any] | None) -> None:
        name = type(estimator).__name__
        self.log(
            "  " * self.depth + f"fit {name}: {len(X)} rows x {len(X[0])} features"
        )
        self.depth += 1

    def on_fit_end(self, estimator: Any) -> None:
        learned = ", ".join(learned_attributes(estimator))
        self.log("  " * self.depth + f"learned {learned}")
        self.depth -= 1


class History(Callback):
    """Record every event and every loss, for a test, a report or a chart."""

    def __init__(self) -> None:
        self.events: list[tuple[str, str]] = []
        self.losses: list[float] = []

    def on_fit_start(self, estimator: Any, X: Rows, y: list[Any] | None) -> None:
        self.events.append(("start", type(estimator).__name__))

    def on_epoch_end(self, estimator: Any, epoch: int, loss: float) -> None:
        self.losses.append(loss)

    def on_fit_end(self, estimator: Any) -> None:
        self.events.append(("end", type(estimator).__name__))


class EarlyStopping(Callback):
    """Stop when the loss has not improved by min_delta for `patience` epochs."""

    def __init__(self, min_delta: float = 0.0, patience: int = 3) -> None:
        self.min_delta = min_delta
        self.patience = patience

    def on_fit_start(self, estimator: Any, X: Rows, y: list[Any] | None) -> None:
        self.best, self.waited = math.inf, 0  # reset, so one object serves many fits

    def on_epoch_end(self, estimator: Any, epoch: int, loss: float) -> None:
        if loss < self.best - self.min_delta:
            self.best, self.waited = loss, 0
        else:
            self.waited += 1
            if self.waited >= self.patience:
                estimator.stop_training = True  # the flag the training loop checks
