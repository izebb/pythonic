"""The model registry: a factory that builds estimators by name.

Each estimator class registers itself with @register("name"). Code that reads a
config file calls make_model("knn", n_neighbors=15) and never imports the class.
"""

from collections.abc import Callable
from typing import Any

from minilearn.base import BaseEstimator

MODELS: dict[str, type[BaseEstimator]] = {}


def _same_class(a: type, b: type) -> bool:
    """True for one class defined twice: a reloaded module or a rerun notebook cell."""
    return (a.__module__, a.__qualname__) == (b.__module__, b.__qualname__)


def register[E: type[BaseEstimator]](name: str) -> Callable[[E], E]:
    """Class decorator: add the class to MODELS under name."""

    def decorator(cls: E) -> E:
        if name in MODELS and not _same_class(MODELS[name], cls):
            taken = MODELS[name].__name__
            raise ValueError(f"model name {name!r} is already used by {taken}")
        MODELS[name] = cls
        return cls

    return decorator


def make_model(name: str, **params: Any) -> BaseEstimator:
    """Factory: build a new estimator registered under name."""
    try:
        cls = MODELS[name]
    except KeyError:
        known = ", ".join(sorted(MODELS))
        raise ValueError(f"unknown model {name!r}; choose from: {known}") from None
    return cls(**params)


def available_models() -> list[str]:
    return sorted(MODELS)
