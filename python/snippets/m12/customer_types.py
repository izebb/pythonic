"""Types for the nested records in data/customers.json."""

import json
from pathlib import Path
from typing import Literal, NotRequired, TypedDict, cast

type Plan = Literal["basic", "standard", "premium"]


class Address(TypedDict):
    street: str
    city: str
    region: str
    postal_code: NotRequired[str]  # missing for C00005 and C00014


class Order(TypedDict):
    order_id: str
    date: str
    items: int
    amount: float


class Customer(TypedDict):
    customer_id: str
    name: str
    email: str
    signup_date: str
    plan: Plan
    address: Address
    tags: list[str]
    orders: list[Order]
    phone: NotRequired[str | None]  # absent for most records, null for C00010


class CustomerExport(TypedDict):
    exported_at: str
    count: int
    customers: list[Customer]


def load_export(path: Path) -> CustomerExport:
    """Read the export file. json.load() returns Any, so cast the result."""
    with path.open(encoding="utf-8") as f:
        return cast(CustomerExport, json.load(f))
