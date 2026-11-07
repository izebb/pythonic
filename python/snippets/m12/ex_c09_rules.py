"""Churn warning rules in a typed registry (2 bugs)."""

import csv
from collections.abc import Callable
from typing import TypedDict


class CustomerRow(TypedDict):
    customer_id: str
    contract: str
    tenure_months: int
    logins_last_30d: int


type Rule = Callable[[CustomerRow], bool]


def new_customer(row: CustomerRow) -> bool:
    return row["tenure_months"] <= 6


def inactive(logins: int) -> bool:
    return logins <= 3


def monthly_contract(row: CustomerRow) -> str:
    return "yes" if row["contract"] == "month-to-month" else ""


RULES: dict[str, Rule] = {
    "new": new_customer,
    "inactive": inactive,
    "monthly": monthly_contract,
}


def load_rows(path: str) -> list[CustomerRow]:
    with open(path, encoding="utf-8", newline="") as f:
        return [
            {
                "customer_id": r["customer_id"],
                "contract": r["contract"],
                "tenure_months": int(r["tenure_months"]),
                "logins_last_30d": int(r["logins_last_30d"]),
            }
            for r in csv.DictReader(f)
        ]


rows = load_rows("data/customers.csv")
for name, rule in RULES.items():
    print(f"{name:<9} {sum(rule(row) for row in rows):>5}")
# TODO: fix the two rules so that every entry is a Rule
