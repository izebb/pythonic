"""A first draft of two cleaning functions. It has bugs on purpose."""


def parse_price(text: str) -> float:
    return float(text.strip("$"))


def normalize_regions(values: list[str]) -> list[str]:
    return [value.title() for value in values]
