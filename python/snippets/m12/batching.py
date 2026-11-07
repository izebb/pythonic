"""Generic helpers: the first item, mini-batches and a rolling window."""

from collections import deque
from collections.abc import Iterator, Sequence


def first[T](items: Sequence[T]) -> T:
    """Return the first item; its type is the item type of the sequence."""
    return items[0]


def batches[T](items: Sequence[T], size: int) -> Iterator[list[T]]:
    """Yield lists of at most `size` items, in order."""
    for start in range(0, len(items), size):
        yield list(items[start : start + size])


class Window[T]:
    """Keep the last `size` items that were pushed."""

    def __init__(self, size: int) -> None:
        self.items: deque[T] = deque(maxlen=size)

    def push(self, item: T) -> None:
        self.items.append(item)

    def latest(self) -> list[T]:
        return list(self.items)
