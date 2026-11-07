"""BaseEstimator and the mixins.

fit(), predict() and transform() are template methods. They run the shared
steps (validate, notify the callbacks, check that the model is fitted) and call
one hook that each subclass writes: _fit(), _predict() or _transform().
"""

import inspect
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, Self, final

from minilearn.callbacks import Callback
from minilearn.metrics import accuracy_score, r2_score

type Rows = list[list[float]]


class NotFittedError(ValueError, AttributeError):
    """Raised when a model or transformer is used before fit()."""


def check_is_fitted(estimator: object) -> None:
    """Raise NotFittedError if the object has no learned attribute (name ending _)."""
    learned = [k for k in vars(estimator) if k.endswith("_") and not k.startswith("__")]
    if not learned:
        name = type(estimator).__name__
        raise NotFittedError(f"{name} is not fitted yet; call fit() first")


def check_X(X: Sequence[Sequence[float]], owner: str) -> Rows:
    """Return X as a list of float rows, or raise ValueError with a clear message."""
    if len(X) == 0:
        raise ValueError(f"{owner}: X is empty")
    width = len(X[0])
    for i, row in enumerate(X):
        if len(row) != width:
            message = f"{owner}: row {i} has length {len(row)}, expected {width}"
            raise ValueError(message)
    return [[float(v) for v in row] for row in X]


class BaseEstimator(ABC):
    """Parameters, repr, equality and the fit() template for every estimator."""

    _requires_y = True  # transformers set this to False

    @classmethod
    def _get_param_names(cls) -> list[str]:
        params = inspect.signature(cls.__init__).parameters.values()
        skip = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
        return [p.name for p in params if p.name != "self" and p.kind not in skip]

    def get_params(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self._get_param_names()}

    def set_params(self, **params: Any) -> Self:
        valid = self._get_param_names()
        for name, value in params.items():
            if name not in valid:
                raise ValueError(
                    f"Invalid parameter {name!r} for {type(self).__name__}. "
                    f"Valid: {valid}"
                )
            setattr(self, name, value)
        return self

    def __repr__(self) -> str:
        args = ", ".join(f"{k}={v!r}" for k, v in self.get_params().items())
        return f"{type(self).__name__}({args})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BaseEstimator):
            return NotImplemented
        return type(self) is type(other) and self.get_params() == other.get_params()

    @final  # a type checker reports any subclass that overrides the template
    def fit(
        self,
        X: Sequence[Sequence[float]],
        y: Sequence[Any] | None = None,
        *,
        callbacks: Sequence[Callback] = (),
    ) -> Self:
        """Template method: validate, notify, learn (_fit), notify, return self."""
        rows, labels = self._validate(X, y)
        self._callbacks = tuple(callbacks)  # the hook can send epoch events
        self.stop_training = False  # an observer may set this to True
        try:
            for callback in self._callbacks:
                callback.on_fit_start(self, rows, labels)
            self._fit(rows, labels)
            self.n_features_in_ = len(rows[0])
            for callback in self._callbacks:
                callback.on_fit_end(self)
        finally:
            self._callbacks = ()  # do not keep the observers after fit()
        return self

    def _notify_epoch(self, epoch: int, loss: float) -> None:
        """For iterative hooks: send on_epoch_end to the callbacks of this fit()."""
        for callback in self._callbacks:
            callback.on_epoch_end(self, epoch, loss)

    def _validate(
        self, X: Sequence[Sequence[float]], y: Sequence[Any] | None
    ) -> tuple[Rows, list[Any] | None]:
        name = type(self).__name__
        rows = check_X(X, name)
        if y is None:
            if self._requires_y:
                raise ValueError(f"{name}.fit() needs y")
            return rows, None
        labels = list(y)
        if len(labels) != len(rows):
            raise ValueError(f"{name}: X has {len(rows)} rows but y has {len(labels)}")
        return rows, labels

    def _check_input(self, X: Sequence[Sequence[float]]) -> Rows:
        """Shared checks of predict() and transform()."""
        check_is_fitted(self)
        name = type(self).__name__
        rows = check_X(X, name)
        if len(rows[0]) != self.n_features_in_:
            raise ValueError(
                f"{name}: X has {len(rows[0])} features, "
                f"but fit() saw {self.n_features_in_}"
            )
        return rows

    @abstractmethod
    def _fit(self, X: Rows, y: list[Any] | None) -> None:
        """The hook: learn from validated data and set attributes ending in _."""


class TransformerMixin:
    """transform() and fit_transform() for transformers."""

    _requires_y = False

    def transform(self, X: Sequence[Sequence[float]]) -> Rows:
        return self._transform(self._check_input(X))

    def fit_transform(
        self,
        X: Sequence[Sequence[float]],
        y: Sequence[Any] | None = None,
        *,
        callbacks: Sequence[Callback] = (),
    ) -> Rows:
        return self.fit(X, y, callbacks=callbacks).transform(X)


class PredictorMixin:
    """predict() for regressors and classifiers."""

    def predict(self, X: Sequence[Sequence[float]]) -> list[Any]:
        return self._predict(self._check_input(X))


class RegressorMixin(PredictorMixin):
    def score(self, X: Sequence[Sequence[float]], y: Sequence[float]) -> float:
        """R²: higher is better, 1.0 is perfect."""
        return r2_score(list(y), self.predict(X))


class ClassifierMixin(PredictorMixin):
    def score(self, X: Sequence[Sequence[float]], y: Sequence[Any]) -> float:
        """Accuracy: higher is better, 1.0 is perfect."""
        return accuracy_score(list(y), self.predict(X))
