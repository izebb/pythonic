"""Parse CSV fields with a return type that follows the requested kind."""

from typing import Literal, overload

type Kind = Literal["int", "float", "bool"]


@overload
def parse_field(text: str, kind: Literal["int"]) -> int: ...
@overload
def parse_field(text: str, kind: Literal["float"]) -> float: ...
@overload
def parse_field(text: str, kind: Literal["bool"]) -> bool: ...
def parse_field(text: str, kind: Kind) -> int | float | bool:
    if kind == "int":
        return int(text)
    if kind == "float":
        return float(text)
    if text not in ("0", "1"):
        raise ValueError(f"not a 0/1 flag: {text!r}")
    return text == "1"


with open("data/customers.csv", encoding="utf-8") as f:
    header = f.readline().strip().split(",")
    first = dict(zip(header, f.readline().strip().split(","), strict=True))

tenure = parse_field(first["tenure_months"], "int")
charges = parse_field(first["monthly_charges"], "float")
autopay = parse_field(first["has_autopay"], "bool")
print(first["customer_id"], tenure, charges, autopay)
print(f"Charges times tenure: {tenure * charges:,.2f}")

assert (tenure, autopay) == (72, False)
assert isinstance(charges, float)
