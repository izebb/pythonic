# price_chain.py: turn a low-level ValueError into a clear data error.


class DataValidationError(Exception):
    """A value in the input data breaks a rule."""


def parse_price(text, line_number):
    try:
        return float(text.removeprefix("$").replace(",", ""))
    except ValueError as err:
        message = f"line {line_number}: unit_price {text!r} is not a price"
        raise DataValidationError(message) from err


print(parse_price("$1,299.00", 12))
print(parse_price("N/A", 221))
