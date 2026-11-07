"""Summarize data/customers.json per region into typed records."""

from pathlib import Path
from typing import TypedDict

from customer_types import Customer, load_export


class RegionSummary(TypedDict):
    customers: int
    orders: int
    spend: float
    top_customer: str


def spend(customer: Customer) -> float:
    return sum(order["amount"] for order in customer["orders"])


def summarize_regions(customers: list[Customer]) -> dict[str, RegionSummary]:
    groups: dict[str, list[Customer]] = {}
    for customer in customers:
        groups.setdefault(customer["address"]["region"], []).append(customer)
    summaries: dict[str, RegionSummary] = {}
    for region, members in sorted(groups.items()):
        top = max(members, key=spend)
        summaries[region] = {
            "customers": len(members),
            "orders": sum(len(c["orders"]) for c in members),
            "spend": round(sum(spend(c) for c in members), 2),
            "top_customer": top["name"],
        }
    return summaries


customers = load_export(Path("data/customers.json"))["customers"]
summaries = summarize_regions(customers)
print(f"{'Region':<7} {'Customers':>9} {'Orders':>6} {'Spend':>10}  Top customer")
for region, s in summaries.items():
    print(
        f"{region:<7} {s['customers']:>9} {s['orders']:>6} {s['spend']:>10,.2f}"
        f"  {s['top_customer']}"
    )

assert sum(s["customers"] for s in summaries.values()) == 20
assert sum(s["orders"] for s in summaries.values()) == 48
