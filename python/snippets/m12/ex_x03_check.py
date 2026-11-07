"""Which return type does mypy pick for each call?"""

from typing import reveal_type

from ex_x03_fields import parse_field

reveal_type(parse_field("72", "int"))
reveal_type(parse_field("84.69", "float"))
reveal_type(parse_field("0", "bool"))
parse_field("72", "date")
