"""Score churn risk in data/customers.csv with typed, pluggable rules."""

import csv
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Literal, Protocol, TypedDict, get_args

type Plan = Literal["basic", "standard", "premium"]
type Contract = Literal["month-to-month", "one-year", "two-year"]


class CustomerRow(TypedDict):
    customer_id: str
    plan: Plan
    contract: Contract
    has_autopay: bool
    tenure_months: int
    monthly_charges: float
    total_charges: float | None  # blank for 10 brand-new customers
    support_tickets: int
    logins_last_30d: int
    churned: bool


def parse_choice[T](text: str, allowed: tuple[T, ...]) -> T:
    """Return text as one of the allowed literal values, or raise ValueError."""
    for value in allowed:
        if value == text:
            return value
    raise ValueError(f"{text!r} is not one of {allowed}")


def parse_row(raw: dict[str, str]) -> CustomerRow:
    """Convert one CSV row of text into a typed record."""
    total = raw["total_charges"]
    return {
        "customer_id": raw["customer_id"],
        "plan": parse_choice(raw["plan"], get_args(Plan.__value__)),
        "contract": parse_choice(raw["contract"], get_args(Contract.__value__)),
        "has_autopay": raw["has_autopay"] == "1",
        "tenure_months": int(raw["tenure_months"]),
        "monthly_charges": float(raw["monthly_charges"]),
        "total_charges": float(total) if total else None,
        "support_tickets": int(raw["support_tickets"]),
        "logins_last_30d": int(raw["logins_last_30d"]),
        "churned": raw["churned"] == "1",
    }


def load_customers(path: Path) -> list[CustomerRow]:
    with path.open(encoding="utf-8", newline="") as f:
        return [parse_row(raw) for raw in csv.DictReader(f)]


type Rule = Callable[[CustomerRow], bool]

RULES: dict[str, tuple[Rule, float]] = {
    "month_to_month": (lambda c: c["contract"] == "month-to-month", 2.0),
    "new_customer": (lambda c: c["tenure_months"] <= 6, 2.0),
    "inactive": (lambda c: c["logins_last_30d"] <= 3, 1.5),
    "many_tickets": (lambda c: c["support_tickets"] >= 3, 1.0),
    "no_autopay": (lambda c: not c["has_autopay"], 0.5),
}


class Scorer(Protocol):
    def score(self, customer: CustomerRow) -> float: ...


class RuleScorer:
    """Add up the weights of the rules that a customer matches."""

    def __init__(self, rules: dict[str, tuple[Rule, float]]) -> None:
        self.rules = rules

    def score(self, customer: CustomerRow) -> float:
        return sum(weight for rule, weight in self.rules.values() if rule(customer))


def top_k[T](items: Iterable[T], k: int, key: Callable[[T], float]) -> list[T]:
    return sorted(items, key=key, reverse=True)[:k]


def churn_rate(customers: list[CustomerRow]) -> float:
    return sum(c["churned"] for c in customers) / len(customers)


def mean_known(values: Iterable[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return sum(known) / len(known) if known else None


def report(customers: list[CustomerRow], scorer: Scorer, k: int) -> None:
    print(f"Customers: {len(customers):,}  overall churn: {churn_rate(customers):.1%}")
    for name, (rule, weight) in RULES.items():
        hits = [c for c in customers if rule(c)]
        rate = churn_rate(hits)
        print(f"  {name:<15} w={weight:<4} {len(hits):>5,} hit, churn {rate:.1%}")
    flagged = top_k(customers, k, key=scorer.score)
    print(f"Top {k} by score: churn {churn_rate(flagged):.1%}")
    mean_total = mean_known(c["total_charges"] for c in customers)
    print("Mean total charges:", "n/a" if mean_total is None else f"{mean_total:,.2f}")


if __name__ == "__main__":
    customers = load_customers(Path("data/customers.csv"))
    report(customers, RuleScorer(RULES), k=500)
    blanks = sum(c["total_charges"] is None for c in customers)
    assert blanks == 10
    assert round(churn_rate(customers), 4) == 0.1926
    assert RuleScorer(RULES).score(customers[0]) <= sum(w for _, w in RULES.values())
