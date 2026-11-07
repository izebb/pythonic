"""Pipeline (module 20) and PipelineBuilder (new in module 22).

Pipeline stores `steps` unchanged and validates them in fit(), as scikit-learn
does. PipelineBuilder runs the same check_steps() in build(), so a mistake
fails before any training starts.
"""

from collections.abc import Iterator, Sequence
from typing import Any, Self

from minilearn.base import BaseEstimator, Rows

type Step = tuple[str, Any]


def check_steps(steps: Sequence[Step]) -> None:
    if not steps:
        raise ValueError("a Pipeline needs at least one step")
    names = [name for name, _ in steps]
    if len(set(names)) != len(names):
        raise ValueError(f"step names must be unique, got {names}")
    for name, step in steps[:-1]:
        if not hasattr(step, "transform"):
            raise TypeError(f"step {name!r} must have a transform() method")


class Pipeline(BaseEstimator):
    """Named steps: transformers first, a model last. Indexable like a list."""

    _requires_y = False  # the last step decides whether it needs y

    def __init__(self, steps: list[Step]) -> None:
        self.steps = steps  # stored unchanged, scikit-learn style; fit() validates

    @classmethod
    def builder(cls) -> "PipelineBuilder":
        return PipelineBuilder()

    # --- container methods (module 20) ---------------------------------
    def __repr__(self) -> str:
        lines = [f"    ({name!r}, {step!r})," for name, step in self.steps]
        return "Pipeline([\n" + "\n".join(lines) + "\n])"

    def __len__(self) -> int:
        return len(self.steps)

    def __getitem__(self, key: int | slice | str) -> Any:
        if isinstance(key, str):
            for name, step in self.steps:
                if name == key:
                    return step
            raise KeyError(key)
        if isinstance(key, slice):
            return Pipeline(self.steps[key])
        if isinstance(key, int):
            return self.steps[key][1]
        kind = type(key).__name__
        raise TypeError(f"Pipeline indices must be int, slice or str, not {kind}")

    def __iter__(self) -> Iterator[Step]:
        return iter(self.steps)

    # --- estimator methods: the template fit() calls this hook ---------
    def _fit(self, X: Rows, y: list[Any] | None) -> None:
        check_steps(self.steps)  # validation at the start of fit()
        for _, step in self.steps[:-1]:
            X = step.fit(X, y, callbacks=self._callbacks).transform(X)
        self[-1].fit(X, y, callbacks=self._callbacks)  # the same observers

    def _transform(self, X: Sequence[Sequence[float]]) -> Any:
        for _, step in self.steps[:-1]:
            X = step.transform(X)  # transform only: no refit on new data
        return X

    def predict(self, X: Sequence[Sequence[float]]) -> list[Any]:
        return self[-1].predict(self._transform(X))

    def score(self, X: Sequence[Sequence[float]], y: Sequence[Any]) -> float:
        return self[-1].score(self._transform(X), y)


class PipelineBuilder:
    """Build a Pipeline one named step at a time: .add(...).add(...).build()."""

    def __init__(self) -> None:
        self._steps: list[Step] = []

    def add(self, name: str, step: Any) -> Self:
        if not name.isidentifier():
            raise ValueError(f"step name {name!r} is not a valid identifier")
        if any(existing == name for existing, _ in self._steps):
            raise ValueError(f"step {name!r} was already added")
        self._steps.append((name, step))
        return self  # returning self makes the calls chainable

    def build(self) -> Pipeline:
        check_steps(self._steps)  # fail now, not later inside fit()
        return Pipeline(list(self._steps))
