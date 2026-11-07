"""A call-counting decorator that keeps the signature of the function."""

import functools
import time
from collections.abc import Callable

CALLS: dict[str, int] = {}
SECONDS: dict[str, float] = {}


def timed[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Count the calls and add up the run time of `func`."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            CALLS[func.__name__] = CALLS.get(func.__name__, 0) + 1
            SECONDS[func.__name__] = SECONDS.get(func.__name__, 0.0) + (
                time.perf_counter() - start
            )

    return wrapper


@timed
def scale(data: list[float], factor: float = 1.0) -> list[float]:
    return [round(value * factor, 2) for value in data]


print(scale([21.0, 21.9], 1.8))
print(scale([1.0, 2.0], factor=0.5))
print(scale.__name__, "called", CALLS["scale"], "times")

assert CALLS["scale"] == 2
assert SECONDS["scale"] >= 0.0
