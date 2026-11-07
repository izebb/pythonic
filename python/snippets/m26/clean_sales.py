"""clean_sales.py: a repeatable cleaning pipeline for the point-of-sale export.

Usage: python clean_sales.py data/sales_raw.csv output/sales_clean.csv
"""

import argparse
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

NA_TOKENS = ["", "N/A", "-"]
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%B %d, %Y"]
REGIONS = ["North", "South", "East", "West"]
DISCOUNTS = [0.0, 0.05, 0.1, 0.2]
KEY = ["order_id", "product_id"]
MIN_QTY, MAX_QTY = 1, 50

Step = Callable[[pd.DataFrame], tuple[pd.DataFrame, int]]


# --- Steps: each returns the new table and the number of rows or cells changed ---
def price_to_float(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    text = df["unit_price"]
    price = pd.to_numeric(text.str.replace(r"[$,]", "", regex=True), errors="coerce")
    if price.isna().sum() != text.isna().sum():
        raise ValueError("unit_price: some prices could not be converted")
    return df.assign(unit_price=price), int(text.notna().sum())


def normalize_text(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    region = df["region"].str.strip().str.title()
    product = df["product"].str.strip().str.replace(r"\s+", " ", regex=True)
    changed = ((region != df["region"]) & df["region"].notna()).sum()
    changed += (product != df["product"]).sum()
    return df.assign(region=region, product=product), int(changed)


def parse_dates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    text = df["order_date"]
    parts = [pd.to_datetime(text, format=f, errors="coerce") for f in DATE_FORMATS]
    dates = parts[0]
    for part in parts[1:]:
        dates = dates.combine_first(part)
    if dates.isna().any():
        bad = text[dates.isna()].tolist()[:5]
        raise ValueError(f"order_date: unknown format, for example {bad}")
    changed = (text != dates.dt.strftime("%Y-%m-%d")).sum()
    return df.assign(order_date=dates), int(changed)


def drop_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    out = df.drop_duplicates()
    return out, len(df) - len(out)


def repair_quantity(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    implied = df["revenue"] / (df["unit_price"] * (1 - df["discount"]))
    whole = implied.round()
    bad = ~df["quantity"].between(MIN_QTY, MAX_QTY)
    fix = bad & ((implied - whole).abs() < 0.01) & whole.between(MIN_QTY, MAX_QTY)
    quantity = df["quantity"].mask(fix, whole).astype("int64")
    return df.assign(quantity=quantity, quantity_repaired=fix), int(fix.sum())


def make_fill_from_reference(products: pd.DataFrame, stores: pd.DataFrame) -> Step:
    price_ref = products.set_index("product_id")["unit_price"]
    region_ref = stores.set_index("store_id")["region"]

    def fill_from_reference(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        price = df["product_id"].map(price_ref)
        region = df["store_id"].map(region_ref)
        known_price = df["unit_price"].notna()
        known_region = df["region"].notna()
        if (df["unit_price"][known_price] != price[known_price]).any():
            raise ValueError("unit_price conflicts with products.csv")
        if (df["region"][known_region] != region[known_region]).any():
            raise ValueError("region conflicts with stores.csv")
        changed = (~known_price).sum() + (~known_region).sum()
        out = df.assign(
            unit_price=df["unit_price"].fillna(price),
            region=df["region"].fillna(region),
        )
        return out, int(changed)

    return fill_from_reference


def fill_discount(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    implied = (1 - df["revenue"] / (df["unit_price"] * df["quantity"])).round(2)
    gap = df["discount"].isna()
    return df.assign(discount=df["discount"].fillna(implied)), int(gap.sum())


def label_channel(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    gap = df["channel"].isna()
    return df.assign(channel=df["channel"].fillna("unknown")), int(gap.sum())


# --- Validation ---------------------------------------------------------------
def validate(
    df: pd.DataFrame, products: pd.DataFrame, stores: pd.DataFrame
) -> list[str]:
    """Return one message per failed rule. An empty list means the table is valid."""
    problems = []
    for c in ["order_id", "order_date", "store_id", "product_id", "unit_price"]:
        if df[c].isna().any():
            problems.append(f"{c}: {df[c].isna().sum()} missing")
    if df.duplicated(subset=KEY).any():
        problems.append(f"key: {df.duplicated(subset=KEY).sum()} duplicates")
    bad_qty = ~df["quantity"].between(MIN_QTY, MAX_QTY)
    if bad_qty.any():
        problems.append(f"quantity: {bad_qty.sum()} outside {MIN_QTY}..{MAX_QTY}")
    if not df["discount"].isin(DISCOUNTS).all():
        problems.append("discount: values outside the allowed list")
    if not df["region"].isin(REGIONS).all():
        problems.append("region: unknown values")
    expected = df["unit_price"] * df["quantity"] * (1 - df["discount"])
    if not np.isclose(expected, df["revenue"], atol=0.01).all():
        problems.append("revenue: does not match price x quantity x (1 - discount)")
    for c, ref in [("store_id", stores), ("product_id", products)]:
        orphans = ~df[c].isin(ref[c])
        if orphans.any():
            problems.append(f"{c}: {orphans.sum()} orphan rows")
    return problems


# --- Pipeline -------------------------------------------------------------------
def run_pipeline(
    raw: pd.DataFrame, steps: list[Step]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run each step in order and return the clean table and the cleaning log."""
    df, log = raw, []
    for step in steps:
        rows_in = len(df)
        df, changed = step(df)
        log.append(
            {
                "step": step.__name__,
                "rows_in": rows_in,
                "rows_out": len(df),
                "changed": changed,
            }
        )
    return df, pd.DataFrame(log)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean the point-of-sale export.")
    parser.add_argument("source", type=Path, help="raw CSV, e.g. data/sales_raw.csv")
    parser.add_argument("target", type=Path, help="clean CSV to write")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args(argv)

    raw = pd.read_csv(args.source, keep_default_na=False, na_values=NA_TOKENS)
    products = pd.read_csv(args.data_dir / "products.csv")
    stores = pd.read_csv(args.data_dir / "stores.csv")
    steps = [
        price_to_float,
        normalize_text,
        parse_dates,
        drop_duplicates,
        make_fill_from_reference(products, stores),
        repair_quantity,
        fill_discount,
        label_channel,
    ]
    clean, log = run_pipeline(raw, steps)

    print(f"Cleaning report: {args.source}")
    print(log.to_string(index=False))
    gaps = clean.isna().sum()
    print("Gaps left:", gaps[gaps > 0].to_dict())
    problems = validate(clean, products, stores)
    if problems:
        print("Validation FAILED:")
        for message in problems:
            print(" -", message)
        return 1
    print("Validation passed: 0 problems")
    args.target.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(args.target, index=False)
    log.to_csv(args.target.with_name("cleaning_log.csv"), index=False)
    print(f"Wrote {len(clean)} rows to {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
