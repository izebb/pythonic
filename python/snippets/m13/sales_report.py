"""Quality report for data/sales_raw.csv: duplicates, prices, quantities, regions."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

RAW_PATH = Path("data") / "sales_raw.csv"
MISSING_TOKENS = {"", "N/A", "-"}
MAX_QUANTITY = 50  # thresholds.max_quantity in data/config.json

Row = dict[str, str]


def read_rows(path: Path) -> list[Row]:
    """Read the CSV file into a list of dicts, one per line."""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def drop_duplicates(rows: list[Row]) -> list[Row]:
    """Keep the first copy of each row, in the original order."""
    seen: set[tuple[str, ...]] = set()
    unique = []
    for row in rows:
        key = tuple(row.values())
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return unique


def normalize_region(text: str) -> str:
    """Return the region in title case, or "Unknown" for a missing token."""
    region = text.strip().title()
    return "Unknown" if region in MISSING_TOKENS else region


def parse_price(text: str) -> float | None:
    """Turn "$1,299.00" into 1299.0. Return None when the text is not a price."""
    try:
        return float(text.removeprefix("$").replace(",", ""))
    except ValueError:
        return None


def build_report(rows: list[Row]) -> list[str]:
    """Return the report as a list of lines."""
    unique = drop_duplicates(rows)
    parsed = [parse_price(row["unit_price"]) for row in unique]
    prices = [price for price in parsed if price is not None]
    bad_ids = [
        row["order_id"]
        for row in unique
        if not 1 <= int(row["quantity"]) <= MAX_QUANTITY
    ]
    revenue: defaultdict[str, float] = defaultdict(float)
    line_counts: Counter[str] = Counter()
    for row in unique:
        region = normalize_region(row["region"])
        revenue[region] += float(row["revenue"])
        line_counts[region] += 1

    report = [
        f"Rows read: {len(rows)}",
        f"Duplicates removed: {len(rows) - len(unique)}",
        f"Prices parsed: {len(prices)} of {len(unique)}",
        f"Mean unit price: {sum(prices) / len(prices):.2f}",
        f"Bad quantities: {len(bad_ids)} ({', '.join(bad_ids[:3])}, ...)",
        "Revenue by region:",
    ]
    for region, total in sorted(revenue.items(), key=lambda kv: kv[1], reverse=True):
        report.append(f"  {region:<8} {total:10.2f}  ({line_counts[region]} lines)")
    return report


def main() -> None:
    """Print the quality report of the raw sales file."""
    print("\n".join(build_report(read_rows(RAW_PATH))))


if __name__ == "__main__":
    main()
