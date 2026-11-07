"""Three bugs that the Customer TypedDict exposes."""

from pathlib import Path

from customer_types import Customer, load_export


def total_spend(customer: Customer) -> float:
    return round(sum(order["ammount"] for order in customer["orders"]), 2)


def upgrade(customer: Customer) -> None:
    customer["plan"] = "gold"


def postal_codes(customers: list[Customer]) -> list[str]:
    return [customer["address"]["postal_code"] for customer in customers]


customers = load_export(Path("data/customers.json"))["customers"]
print(total_spend(customers[0]))
