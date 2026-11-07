# monthly_report.py: turn the monthly report folder into summary files.
# Settings come from data/config.json. Inputs stay in data/; results go to output/.

import csv
import json
from pathlib import Path

CONFIG_PATH = Path("data/config.json")
REQUIRED = [
    "order_id",
    "order_date",
    "store_id",
    "product",
    "category",
    "quantity",
    "revenue",
]


def load_config(path):
    """Return the config dict and fail fast if the reports folder is missing."""
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    reports_dir = Path(config["input"]["reports_dir"])
    if not reports_dir.is_dir():
        raise FileNotFoundError(f"reports folder not found: {reports_dir.as_posix()}")
    return config


def read_report(path, min_qty, max_qty):
    """Return (valid rows, rejected count, note) for one monthly CSV file."""
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
        if sorted(header) != sorted(REQUIRED):
            raise ValueError(f"{path.name}: unexpected columns {header}")
        note = "ok" if header == REQUIRED else "column order differs, read by name"
        rows = []
        rejected = 0
        for row in reader:
            quantity = int(row["quantity"])
            revenue = float(row["revenue"])
            if not min_qty <= quantity <= max_qty or revenue <= 0:
                rejected += 1
                continue
            rows.append({**row, "quantity": quantity, "revenue": revenue})
    return rows, rejected, note


def summarize_month(month, rows):
    """Return one summary row: counts, totals and the top category by revenue."""
    by_category = {}
    for row in rows:
        category = row["category"]
        by_category[category] = by_category.get(category, 0) + row["revenue"]
    return {
        "month": month,
        "rows": len(rows),
        "units": sum(row["quantity"] for row in rows),
        "revenue": round(sum(row["revenue"] for row in rows), 2),
        "top_category": max(by_category, key=by_category.get),
    }


def check_validation(out_dir, min_qty, max_qty):
    """Write a small fixture with known bad rows and check that they are rejected."""
    fixture = out_dir / "validation_fixture.csv"
    with open(fixture, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED)
        writer.writeheader()
        good = {
            "order_id": "T1",
            "order_date": "2024-01-02",
            "store_id": "TEST",
            "product": "Test",
            "category": "Test",
            "quantity": 1,
            "revenue": 9.99,
        }
        writer.writerow(good)
        writer.writerow(good | {"order_id": "T2", "quantity": 0})
        writer.writerow(good | {"order_id": "T3", "quantity": max_qty + 1})
        writer.writerow(good | {"order_id": "T4", "revenue": -5.00})
    rows, rejected, _ = read_report(fixture, min_qty, max_qty)
    assert [row["order_id"] for row in rows] == ["T1"]
    assert rejected == 3
    return rejected, rejected + len(rows)


def main():
    config = load_config(CONFIG_PATH)
    reports_dir = Path(config["input"]["reports_dir"])
    out_dir = Path(config["output"]["dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    min_qty = config["thresholds"]["min_quantity"]
    max_qty = config["thresholds"]["max_quantity"]

    files = sorted(reports_dir.glob("2024-*.csv"))
    months = []
    categories = {}
    rejected_total = 0
    print(f"Monthly report: {config['project']} {config['version']}")
    for path in files:
        rows, rejected, note = read_report(path, min_qty, max_qty)
        rejected_total += rejected
        print(f"  {path.as_posix():26} {len(rows):3} rows  {note}")
        months.append(summarize_month(path.stem, rows))
        for row in rows:
            entry = categories.setdefault(row["category"], {"units": 0, "revenue": 0.0})
            entry["units"] += row["quantity"]
            entry["revenue"] += row["revenue"]

    summary_csv = out_dir / "monthly_summary.csv"
    with open(summary_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(months[0]))
        writer.writeheader()
        writer.writerows(months)

    ranked = sorted(
        categories.items(), key=lambda item: item[1]["revenue"], reverse=True
    )
    category_json = out_dir / "category_summary.json"
    payload = {
        "project": config["project"],
        "source_files": [path.name for path in files],
        "rejected_rows": rejected_total,
        "categories": {
            name: {"units": e["units"], "revenue": round(e["revenue"], 2)}
            for name, e in ranked
        },
    }
    category_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    total = round(sum(m["revenue"] for m in months), 2)
    best = max(months, key=lambda m: m["revenue"])
    print(f"Rows kept: {sum(m['rows'] for m in months)}, rejected: {rejected_total}")
    print(f"Total revenue: {total:,.2f} USD")
    print(f"Best month: {best['month']} ({best['revenue']:,.2f} USD)")
    print(f"Top category: {ranked[0][0]} ({ranked[0][1]['revenue']:,.2f} USD)")
    bad, checked = check_validation(out_dir, min_qty, max_qty)
    print(f"Validation self-test: {bad} of {checked} fixture rows rejected")
    print(f"Wrote {summary_csv.as_posix()} and {category_json.as_posix()}")

    # Self-checks: the summary file must agree with the totals in memory.
    with open(summary_csv, encoding="utf-8", newline="") as f:
        saved = list(csv.DictReader(f))
    assert len(saved) == len(files)
    assert round(sum(float(r["revenue"]) for r in saved), 2) == total
    assert json.loads(category_json.read_text(encoding="utf-8")) == payload


main()
