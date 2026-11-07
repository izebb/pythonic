# product_report.py: clean the product names in data/sales_raw.csv and print
# an aligned report of sales lines per product, checked against the catalog.

import csv
from pathlib import Path

# --- Settings ----------------------------------------------------------------
SALES_FILE = Path("data/sales_raw.csv")
CATALOG_FILE = Path("data/products.csv")
REPORT_FILE = Path("output") / "product_report.txt"
W_ID, W_NAME, W_CAT, W_PRICE, W_LINES, W_SHARE = 6, 28, 12, 10, 7, 8
WIDTH = W_ID + W_NAME + W_CAT + W_PRICE + W_LINES + W_SHARE

# --- Read and clean ----------------------------------------------------------
# The csv module handles the quoted fields ("January 7, 2023", "$1,299.00").
sales_text = SALES_FILE.read_text(encoding="utf-8")
catalog_text = CATALOG_FILE.read_text(encoding="utf-8")
sales_rows = list(csv.reader(sales_text.splitlines()))[1:]  # [1:] skips the header
catalog_rows = list(csv.reader(catalog_text.splitlines()))[1:]

clean_products = []
messy = 0
for row in sales_rows:
    raw_name = row[7]
    clean_name = " ".join(raw_name.split())  # strip ends, collapse inner spaces
    clean_products.append(clean_name)
    messy += raw_name != clean_name  # True counts as 1

# --- Build the report lines --------------------------------------------------
total_lines = len(sales_rows)
report = []
report.append(f"{' Sales lines per product (sales_raw.csv) ':=^{WIDTH}}")
report.append(
    f"{'ID':<{W_ID}}{'Product':<{W_NAME}}{'Category':<{W_CAT}}"
    f"{'Price':>{W_PRICE}}{'Lines':>{W_LINES}}{'Share':>{W_SHARE}}"
)
report.append("-" * WIDTH)

counts = []
names = []
for product_id, name, category, _cost, price, _launch in catalog_rows:
    count = clean_products.count(name)  # exact match with the official name
    counts.append(count)
    names.append(name)
    report.append(
        f"{product_id:<{W_ID}}{name:<{W_NAME}}{category:<{W_CAT}}"
        f"{float(price):>{W_PRICE},.2f}{count:>{W_LINES}}"
        f"{count / total_lines:>{W_SHARE}.1%}"
    )

matched = sum(counts)
best = counts.index(max(counts))
report.append("-" * WIDTH)
report.append(
    f"{'Total':<{W_ID + W_NAME + W_CAT + W_PRICE}}{matched:>{W_LINES},}"
    f"{matched / total_lines:>{W_SHARE}.1%}"
)
report.append("=" * WIDTH)
report.append(f"Sales lines read:          {total_lines:>6,}")
report.append(f"Product names cleaned:     {messy:>6,}")
report.append(f"Lines matched to catalog:  {matched:>6,}")
report.append(f"Lines not matched:         {total_lines - matched:>6,}")
report.append(f"Most frequent product:     {names[best]} ({counts[best]} lines)")

# --- Print and save ----------------------------------------------------------
text = "\n".join(report)
print(text)
REPORT_FILE.parent.mkdir(exist_ok=True)
REPORT_FILE.write_text(text + "\n", encoding="utf-8")

# --- Self-checks -------------------------------------------------------------
assert len(catalog_rows) == 30
assert matched == total_lines, "every clean name must be in the catalog"
assert REPORT_FILE.read_text(encoding="utf-8") == text + "\n"
