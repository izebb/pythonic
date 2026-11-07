"""One function, two call shapes: @overload tells mypy which is which."""

from typing import overload, reveal_type


@overload
def to_fahrenheit(celsius: float) -> float: ...
@overload
def to_fahrenheit(celsius: list[float]) -> list[float]: ...
def to_fahrenheit(celsius: float | list[float]) -> float | list[float]:
    if isinstance(celsius, list):
        return [round(c * 9 / 5 + 32, 1) for c in celsius]
    return round(celsius * 9 / 5 + 32, 1)


reveal_type(to_fahrenheit(21.5))
reveal_type(to_fahrenheit([21.0, 21.9]))
