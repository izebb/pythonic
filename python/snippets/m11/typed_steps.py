"""Compare a loosely typed decorator with one typed with ParamSpec."""

import functools
import time
from collections.abc import Callable
from typing import Any

TIMINGS: dict[str, float] = {}


def timed_loose(func: Callable[..., Any]) -> Callable[..., Any]:
    """Record the duration of each call. The hints hide the signature."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            TIMINGS[func.__name__] = time.perf_counter() - start

    return wrapper


def timed[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Record the duration of each call. The hints keep the signature."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            TIMINGS[func.__name__] = time.perf_counter() - start

    return wrapper


@timed_loose
def to_fahrenheit_loose(celsius: list[float], offset: float) -> list[float]:
    return [round(c * 9 / 5 + offset, 1) for c in celsius]


@timed
def to_fahrenheit(celsius: list[float], offset: float) -> list[float]:
    return [round(c * 9 / 5 + offset, 1) for c in celsius]


def typo_demo() -> None:
    """Never called. Both calls pass the text "32" where a float belongs."""
    to_fahrenheit_loose([21.5, 22.0], "32")
    to_fahrenheit([21.5, 22.0], "32")


if __name__ == "__main__":
    print(to_fahrenheit([21.5, 22.0], 32))
    print(sorted(TIMINGS))
