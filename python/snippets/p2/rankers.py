"""Rank houses by simple value scores. Check with: mypy --strict rankers.py"""

import csv
import heapq
from collections.abc import Callable, Iterable
from typing import Literal, Protocol, TypedDict

type Order = Literal["high", "low"]


class House(TypedDict):
    house_id: str
    neighborhood: str
    sqft: int
    price: int
    school_rating: int | None


class Ranker(Protocol):
    name: str

    def score(self, house: House) -> float: ...


class PricePerSqft:
    name = "price per sqft"

    def score(self, house: House) -> float:
        return house["price"] / house["sqft"]


class SchoolPerPrice:
    name = "school rating per 100k"

    def score(self, house: House) -> float:
        if house["school_rating"] is None:
            return 0.0
        return house["school_rating"] / house["price"] * 100_000


class Largest:
    name = "largest"

    def score(self, house: House) -> float:
        return house["sqft"]


def load(path: str) -> list[House]:
    with open(path, encoding="utf-8", newline="") as file:
        return [
            {
                "house_id": row["house_id"],
                "neighborhood": row["neighborhood"],
                "sqft": int(row["sqft"]),
                "price": int(row["price"]),
                "school_rating": (
                    int(row["school_rating"]) if row["school_rating"] else None
                ),
            }
            for row in csv.DictReader(file)
        ]


def top_k[T](
    items: Iterable[T], k: int, key: Callable[[T], float], order: Order = "high"
) -> list[T]:
    """Return the k items with the highest (or lowest) key, in O(n log k)."""
    if order == "high":
        return heapq.nlargest(k, items, key=key)
    return heapq.nsmallest(k, items, key=key)


def show(ranker: Ranker, houses: list[House], order: Order = "high") -> None:
    print(f"{ranker.name} ({order}):")
    for house in top_k(houses, 3, ranker.score, order):
        print(
            f"  {house['house_id']} {house['neighborhood']:<12}"
            f" {ranker.score(house):>8.1f}"
        )


if __name__ == "__main__":
    houses = load("data/houses.csv")
    show(PricePerSqft(), houses, order="low")
    show(SchoolPerPrice(), houses)
    show(Largest(), houses)
    rated = [house for house in houses if house["school_rating"] is not None]
    assert len(houses) == 3000
    assert len(rated) == 2910
