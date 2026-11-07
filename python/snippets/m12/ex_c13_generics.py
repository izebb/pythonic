"""Generic helpers in the Python 3.12 syntax."""

from collections.abc import Sequence


def invert[K, V](mapping: dict[K, V]) -> dict[V, K]:
    """Swap keys and values: product name -> id becomes id -> name."""
    return {value: key for key, value in mapping.items()}


def largest[N: float](values: Sequence[N]) -> N:
    """Return the largest value; N is float, int or a subtype."""
    best = values[0]
    for value in values[1:]:
        if value > best:
            best = value
    return best


class Labeled[T]:
    """A value with a human-readable label for a report."""

    def __init__(self, label: str, value: T) -> None:
        self.label = label
        self.value = value

    def show(self) -> str:
        return f"{self.label}: {self.value}"


ids = invert({"Wireless Earbuds": "P001", "Espresso Machine": "P006"})
print(ids)
print(largest([3, 25, 1]), largest([21.0, 22.9, 19.3]))
print(Labeled("Max reading", largest([21.0, 22.9])).show())

assert ids["P006"] == "Espresso Machine"
assert largest([3, 25, 1]) == 25
assert Labeled("n", 5).value == 5
