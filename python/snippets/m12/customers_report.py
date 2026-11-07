"""Report spend per plan from data/customers.json."""

from pathlib import Path

from customer_types import Customer, Plan, load_export


def total_spend(customer: Customer) -> float:
    """Return the summed order amounts of one customer."""
    return round(sum(order["amount"] for order in customer["orders"]), 2)


def spend_by_plan(customers: list[Customer]) -> dict[Plan, float]:
    """Return the total order amount of each plan."""
    totals: dict[Plan, float] = {"basic": 0.0, "standard": 0.0, "premium": 0.0}
    for customer in customers:
        totals[customer["plan"]] += total_spend(customer)
    return {plan: round(total, 2) for plan, total in totals.items()}


export = load_export(Path("data/customers.json"))
customers = export["customers"]
print(f"{export['count']} customers, exported at {export['exported_at']}")
first = customers[0]
print(first["name"], first["plan"], total_spend(first))
print(spend_by_plan(customers))
