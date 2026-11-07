"""Generate the synthetic datasets used throughout the course.

Every file is deterministic: one master generator, ``np.random.default_rng(42)``,
spawns one child generator per dataset, so a change to one dataset never shifts
the random numbers of another.

Usage::

    python python/make_data.py              # writes public/data/ and the zip
    python python/make_data.py --out DIR    # writes DIR/ only (no zip)
    python python/make_data.py --out DIR --zip PATH

See ``python/DATA_DICTIONARY.md`` for the schema of every file.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import sqlite3
import time
import unicodedata
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / "public" / "data"
DEFAULT_ZIP = REPO_ROOT / "public" / "downloads" / "course-data.zip"

SEED = 42
ZIP_DATE_TIME = (2025, 1, 1, 0, 0, 0)
FIXED_DOC_TIME = "2025-01-01T00:00:00Z"
SALES_START = "2023-01-01"
SALES_END = "2024-12-31"
SNAPSHOT = date(2024, 12, 31)
REGIONS = ("North", "South", "East", "West")
CATEGORIES = ("Electronics", "Home", "Clothing", "Sports", "Books", "Beauty")
STREAMS = (
    "customers",
    "sales",
    "sales_raw",
    "houses",
    "web_traffic",
    "reviews",
    "sensors",
    "readings",
    "ab_test",
    "logs",
    "reports",
    "customers_json",
    "api",
)

Rng = np.random.Generator


# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

STORES: tuple[tuple[str, str, str, int, str], ...] = (
    ("S01", "Chicago", "North", 2850, "2009-03-14"),
    ("S02", "Minneapolis", "North", 1950, "2012-08-01"),
    ("S03", "Detroit", "North", 1420, "2016-05-21"),
    ("S04", "Houston", "South", 3100, "2008-11-08"),
    ("S05", "Atlanta", "South", 2300, "2011-04-16"),
    ("S06", "Miami", "South", 1680, "2018-09-29"),
    ("S07", "New York", "East", 3400, "2008-02-23"),
    ("S08", "Boston", "East", 2050, "2013-10-12"),
    ("S09", "Philadelphia", "East", 1760, "2017-03-04"),
    ("S10", "Seattle", "West", 2480, "2010-06-19"),
    ("S11", "San Francisco", "West", 1890, "2014-07-26"),
    ("S12", "Denver", "West", 1350, "2023-06-15"),
)


@dataclass(frozen=True)
class Product:
    """One catalog product plus the hidden traits that drive the simulation."""

    product_id: str
    product: str
    category: str
    unit_cost: float
    unit_price: float
    launch_date: str
    popularity: float
    item: str
    aspects: tuple[str, ...]
    rating_bias: float


_CORE = ("quality", "delivery", "price", "service")
_GOODS = (*_CORE, "durability")
_DEVICE = (*_GOODS, "ease_of_use")
_BATTERY = (*_DEVICE, "battery")
_WEAR = (*_GOODS, "size_fit")

PRODUCTS: tuple[Product, ...] = (
    Product(
        "P001",
        "Wireless Earbuds",
        "Electronics",
        31.50,
        79.99,
        "2021-03-01",
        1.6,
        "earbuds",
        _BATTERY,
        0.0,
    ),
    Product(
        "P002",
        "Noise-Cancelling Headphones",
        "Electronics",
        104.00,
        249.00,
        "2020-10-15",
        1.0,
        "headphones",
        _BATTERY,
        0.3,
    ),
    Product(
        "P003",
        "55-inch 4K Smart TV",
        "Electronics",
        845.00,
        1299.00,
        "2021-09-01",
        0.5,
        "TV",
        _DEVICE,
        0.1,
    ),
    Product(
        "P004",
        "14-inch Ultrabook Laptop",
        "Electronics",
        780.00,
        1149.00,
        "2022-02-10",
        0.6,
        "laptop",
        _BATTERY,
        0.2,
    ),
    Product(
        "P005",
        "Smartwatch Series 5",
        "Electronics",
        88.00,
        199.99,
        "2023-09-12",
        1.2,
        "watch",
        _BATTERY,
        -0.2,
    ),
    Product(
        "P006",
        "Espresso Machine",
        "Home",
        162.00,
        349.00,
        "2020-04-20",
        0.6,
        "machine",
        _DEVICE,
        0.4,
    ),
    Product(
        "P007",
        "Robot Vacuum",
        "Home",
        141.00,
        299.99,
        "2024-02-20",
        0.9,
        "vacuum",
        _BATTERY,
        -0.5,
    ),
    Product(
        "P008",
        "Chef's Knife Set",
        "Home",
        48.00,
        129.95,
        "2019-11-05",
        0.8,
        "knives",
        _GOODS,
        0.3,
    ),
    Product(
        "P009",
        "Air Purifier",
        "Home",
        83.00,
        189.00,
        "2021-01-18",
        0.7,
        "purifier",
        _DEVICE,
        0.0,
    ),
    Product(
        "P010",
        "Cotton Bed Sheet Set",
        "Home",
        24.00,
        69.99,
        "2019-06-03",
        1.3,
        "sheets",
        _GOODS,
        0.1,
    ),
    Product(
        "P011",
        "Waterproof Rain Jacket",
        "Clothing",
        44.00,
        119.00,
        "2020-09-01",
        0.9,
        "jacket",
        _WEAR,
        0.0,
    ),
    Product(
        "P012",
        "Merino Wool Sweater",
        "Clothing",
        31.00,
        89.50,
        "2021-10-04",
        0.9,
        "sweater",
        _WEAR,
        0.2,
    ),
    Product(
        "P013",
        "Slim Fit Jeans",
        "Clothing",
        19.50,
        59.99,
        "2019-02-11",
        1.3,
        "jeans",
        _WEAR,
        -0.4,
    ),
    Product(
        "P014",
        "Running Socks 3-Pack",
        "Clothing",
        4.20,
        14.99,
        "2019-05-27",
        1.6,
        "socks",
        _WEAR,
        0.2,
    ),
    Product(
        "P015",
        "Organic Cotton T-Shirt",
        "Clothing",
        6.10,
        19.99,
        "2020-03-16",
        1.8,
        "t-shirt",
        _WEAR,
        0.0,
    ),
    Product(
        "P016",
        "Trail Running Shoes",
        "Sports",
        52.00,
        129.99,
        "2021-04-12",
        1.1,
        "shoes",
        _WEAR,
        0.1,
    ),
    Product(
        "P017",
        "Non-Slip Yoga Mat",
        "Sports",
        11.00,
        34.99,
        "2019-08-19",
        1.4,
        "mat",
        _GOODS,
        0.2,
    ),
    Product(
        "P018",
        "Adjustable Dumbbells",
        "Sports",
        128.00,
        279.00,
        "2020-12-01",
        0.6,
        "dumbbells",
        _DEVICE,
        0.1,
    ),
    Product(
        "P019",
        "Fitness Tracker",
        "Sports",
        39.00,
        99.99,
        "2023-05-02",
        1.2,
        "tracker",
        _BATTERY,
        -0.1,
    ),
    Product(
        "P020",
        "2-Person Camping Tent",
        "Sports",
        76.00,
        189.99,
        "2022-03-07",
        0.6,
        "tent",
        _DEVICE,
        0.0,
    ),
    Product(
        "P021",
        "Harbor Lane Mysteries",
        "Books",
        5.40,
        16.99,
        "2021-06-08",
        1.2,
        "book",
        _CORE,
        0.3,
    ),
    Product(
        "P022",
        "Weeknight Kitchen Cookbook",
        "Books",
        9.80,
        29.99,
        "2020-10-27",
        0.9,
        "cookbook",
        _CORE,
        0.2,
    ),
    Product(
        "P023",
        "A Brief History of Maps",
        "Books",
        7.90,
        24.50,
        "2022-09-13",
        0.6,
        "book",
        _CORE,
        0.1,
    ),
    Product(
        "P024",
        "Statistics Made Simple",
        "Books",
        11.20,
        34.99,
        "2019-01-22",
        0.8,
        "book",
        _CORE,
        0.0,
    ),
    Product(
        "P025",
        "The Mindful Runner",
        "Books",
        4.60,
        14.99,
        "2024-04-09",
        0.9,
        "book",
        _CORE,
        0.1,
    ),
    Product(
        "P026",
        "Vitamin C Face Serum",
        "Beauty",
        6.30,
        24.99,
        "2021-02-01",
        1.3,
        "serum",
        _CORE,
        -0.1,
    ),
    Product(
        "P027",
        "Hydrating Face Cream",
        "Beauty",
        9.10,
        32.00,
        "2020-05-11",
        1.1,
        "cream",
        _CORE,
        0.2,
    ),
    Product(
        "P028",
        "Shampoo and Conditioner Set",
        "Beauty",
        6.80,
        21.50,
        "2019-09-30",
        1.2,
        "set",
        _CORE,
        0.0,
    ),
    Product(
        "P029",
        "Electric Toothbrush",
        "Beauty",
        22.00,
        59.99,
        "2022-01-17",
        0.8,
        "toothbrush",
        _BATTERY,
        0.1,
    ),
    Product(
        "P030",
        "Mineral Sunscreen SPF 50",
        "Beauty",
        4.10,
        15.99,
        "2019-04-15",
        1.4,
        "sunscreen",
        _CORE,
        0.0,
    ),
)

# Relative demand by category and month (index 0 = January).
CATEGORY_WEIGHT = {
    "Electronics": 0.19,
    "Home": 0.17,
    "Clothing": 0.20,
    "Sports": 0.15,
    "Books": 0.13,
    "Beauty": 0.16,
}
CATEGORY_MONTH = {
    "Electronics": (0.9, 0.85, 0.9, 0.9, 0.9, 0.95, 1.0, 1.0, 1.0, 1.0, 1.6, 1.9),
    "Home": (0.95, 0.9, 1.0, 1.0, 1.0, 0.95, 0.95, 0.95, 1.0, 1.05, 1.3, 1.35),
    "Clothing": (0.9, 0.85, 1.0, 1.0, 1.0, 1.0, 0.95, 1.0, 1.2, 1.2, 1.25, 1.35),
    "Sports": (1.0, 0.9, 1.0, 1.1, 1.35, 1.7, 1.75, 1.6, 1.25, 1.0, 0.9, 0.95),
    "Books": (1.0, 0.9, 0.9, 0.9, 0.95, 1.05, 1.2, 1.2, 1.0, 0.95, 1.1, 1.45),
    "Beauty": (0.95, 1.2, 1.0, 1.0, 1.05, 1.0, 1.0, 1.0, 0.95, 1.0, 1.15, 1.35),
}
QUANTITY_PROBS = {
    "Electronics": (0.9, 0.08, 0.015, 0.005, 0.0, 0.0),
    "Home": (0.82, 0.13, 0.04, 0.01, 0.0, 0.0),
    "Clothing": (0.62, 0.24, 0.09, 0.03, 0.01, 0.01),
    "Sports": (0.75, 0.17, 0.05, 0.02, 0.01, 0.0),
    "Books": (0.6, 0.22, 0.1, 0.04, 0.02, 0.02),
    "Beauty": (0.55, 0.25, 0.12, 0.05, 0.02, 0.01),
}
BULK_CATEGORIES = ("Clothing", "Books", "Beauty")
DISCOUNTS = (0.0, 0.05, 0.1, 0.2)

# Retail calendar: multiplier on daily order volume and extra online share.
PROMO_DAYS: dict[str, tuple[float, float, str]] = {
    "2023-07-11": (1.8, 0.25, "summer"),
    "2023-07-12": (1.6, 0.25, "summer"),
    "2023-11-23": (0.6, 0.3, "holiday"),
    "2023-11-24": (3.2, 0.15, "black_friday"),
    "2023-11-25": (1.9, 0.1, "black_friday"),
    "2023-11-26": (1.6, 0.1, "black_friday"),
    "2023-11-27": (2.6, 0.35, "black_friday"),
    "2023-12-25": (0.35, 1.0, "closed"),
    "2024-01-01": (0.5, 0.3, "holiday"),
    "2024-07-16": (1.8, 0.25, "summer"),
    "2024-07-17": (1.6, 0.25, "summer"),
    "2024-11-28": (0.6, 0.3, "holiday"),
    "2024-11-29": (3.4, 0.15, "black_friday"),
    "2024-11-30": (2.0, 0.1, "black_friday"),
    "2024-12-01": (1.7, 0.1, "black_friday"),
    "2024-12-02": (2.8, 0.35, "black_friday"),
    "2024-12-25": (0.35, 1.0, "closed"),
}
SALES_COLUMNS = (
    "order_id",
    "order_date",
    "customer_id",
    "store_id",
    "region",
    "channel",
    "product_id",
    "product",
    "category",
    "unit_price",
    "quantity",
    "discount",
    "revenue",
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def make_rngs(seed: int = SEED) -> dict[str, Rng]:
    """Return one independent child generator per dataset."""
    master = np.random.default_rng(seed)
    return dict(zip(STREAMS, master.spawn(len(STREAMS)), strict=True))


def write_csv(df: pd.DataFrame, path: Path, encoding: str = "utf-8") -> Path:
    """Write a CSV with Unix line endings and no index."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n", encoding=encoding)
    return path


def write_text(path: Path, text: str) -> Path:
    """Write UTF-8 text with Unix line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def write_json(path: Path, obj: Any) -> Path:
    """Write pretty-printed UTF-8 JSON."""
    return write_text(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sigmoid(x: np.ndarray) -> np.ndarray:
    """Logistic function."""
    return 1.0 / (1.0 + np.exp(-x))


def iso(d: date | datetime | pd.Timestamp) -> str:
    """Format a date as ``YYYY-MM-DD``."""
    return d.strftime("%Y-%m-%d")


def products_frame() -> pd.DataFrame:
    """Return the public product catalog columns."""
    return pd.DataFrame(
        {
            "product_id": [p.product_id for p in PRODUCTS],
            "product": [p.product for p in PRODUCTS],
            "category": [p.category for p in PRODUCTS],
            "unit_cost": [p.unit_cost for p in PRODUCTS],
            "unit_price": [p.unit_price for p in PRODUCTS],
            "launch_date": [p.launch_date for p in PRODUCTS],
        }
    )


def stores_frame() -> pd.DataFrame:
    """Return the store table."""
    columns = ["store_id", "city", "region", "size_sqm", "opened"]
    return pd.DataFrame(list(STORES), columns=columns)


# ---------------------------------------------------------------------------
# customers.csv (churn)
# ---------------------------------------------------------------------------


def _tenure_months(rng: Rng, contract: np.ndarray) -> np.ndarray:
    """Draw tenure in months; longer contracts mean longer tenure."""
    n = len(contract)
    scale = np.select(
        [contract == "month-to-month", contract == "one-year"], [15.0, 30.0], 42.0
    )
    shape = np.where(contract == "month-to-month", 0.9, 2.0)
    tenure = 1 + np.floor(rng.gamma(shape, scale / shape, n))
    return np.clip(tenure, 1, 72).astype(int)


def _signup_dates(rng: Rng, tenure: np.ndarray) -> list[str]:
    """Signup date so that whole months to the snapshot equals tenure."""
    month_index = SNAPSHOT.year * 12 + SNAPSHOT.month - 1 - tenure
    days = rng.integers(1, 29, len(tenure))
    return [
        date(int(m // 12), int(m % 12) + 1, int(d)).isoformat()
        for m, d in zip(month_index, days, strict=True)
    ]


def _calibrate_intercept(lin: np.ndarray, target: float) -> float:
    """Find the intercept that makes the mean probability equal ``target``."""
    lo, hi = -15.0, 15.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if sigmoid(lin + mid).mean() > target:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _churn_logit(df: pd.DataFrame, noise: np.ndarray) -> np.ndarray:
    """Hidden churn model: real signal, one interaction, non-linear effects."""
    m2m = (df["contract"] == "month-to-month").to_numpy(float)
    two_year = (df["contract"] == "two-year").to_numpy(float)
    echeck = (df["payment_method"] == "electronic_check").to_numpy(float)
    tenure = df["tenure_months"].to_numpy(float)
    tickets = df["support_tickets"].to_numpy(float)
    logins = df["logins_last_30d"].to_numpy(float)
    charges = df["monthly_charges"].to_numpy(float)
    age = df["age"].to_numpy(float)
    return (
        0.8 * m2m
        - 0.8 * two_year
        + 0.5 * echeck
        - 0.3 * df["has_autopay"].to_numpy(float)
        + 2.4 * np.exp(-tenure / 5.0)
        - 0.008 * tenure
        + 0.012 * (charges - 60.0)
        + 0.7 * (charges > 85)
        + 0.05 * tickets
        + 0.75 * m2m * np.maximum(tickets - 1.0, 0.0)
        + 1.8 * (logins <= 3)
        - 0.02 * logins
        + 0.0022 * (age - 45.0) ** 2
        + noise
    )


def make_customers(rng: Rng, n: int = 5000, n_new: int = 10) -> pd.DataFrame:
    """Customer churn table with a hidden logistic model."""
    contract = rng.choice(
        ["month-to-month", "one-year", "two-year"], n, p=[0.55, 0.25, 0.20]
    )
    plan = rng.choice(["basic", "standard", "premium"], n, p=[0.40, 0.40, 0.20])
    payment = rng.choice(
        ["credit_card", "bank_transfer", "electronic_check", "paypal"],
        n,
        p=[0.27, 0.24, 0.31, 0.18],
    )
    autopay_p = pd.Series(payment).map(
        {
            "credit_card": 0.75,
            "bank_transfer": 0.8,
            "electronic_check": 0.15,
            "paypal": 0.45,
        }
    )
    tenure = _tenure_months(rng, contract)
    new_idx = rng.choice(np.flatnonzero(contract == "month-to-month"), n_new, False)
    tenure[new_idx] = 0
    base_charge = pd.Series(plan).map(
        {"basic": 29.99, "standard": 54.99, "premium": 89.99}
    )
    charges = base_charge.to_numpy() + rng.gamma(2.0, 5.0, n)
    charges *= np.where(contract == "two-year", 0.93, 1.0)
    total = charges * tenure * rng.uniform(0.94, 1.03, n)
    engagement = rng.normal(0.0, 1.0, n)
    df = pd.DataFrame(
        {
            "signup_date": _signup_dates(rng, tenure),
            "age": np.clip(np.round(rng.normal(42, 13, n)), 18, 80).astype(int),
            "region": rng.choice(REGIONS, n, p=[0.24, 0.26, 0.28, 0.22]),
            "plan": plan,
            "contract": contract,
            "payment_method": payment,
            "has_autopay": (rng.random(n) < autopay_p.to_numpy()).astype(int),
            "tenure_months": tenure,
            "monthly_charges": np.round(charges, 2),
            "total_charges": np.where(tenure == 0, np.nan, np.round(total, 2)),
            "support_tickets": np.minimum(
                rng.poisson(0.9 + 0.5 * (plan == "basic") + 0.6 * (tenure < 6)), 12
            ),
            "logins_last_30d": np.minimum(
                rng.poisson(np.exp(2.3 + 0.55 * engagement)), 60
            ),
            "avg_session_minutes": np.round(
                rng.gamma(4.0, 3.5 * np.exp(0.2 * engagement)), 1
            ),
        }
    )
    lin = _churn_logit(df, rng.normal(0.0, 0.3, n))
    prob = sigmoid(lin + _calibrate_intercept(lin, 0.20))
    churned = (rng.random(n) < prob).astype(int)
    churned[tenure == 0] = 0
    df["churned"] = churned
    df = df.sort_values(["signup_date", "age"], kind="stable").reset_index(drop=True)
    df.insert(0, "customer_id", [f"C{i:05d}" for i in range(1, n + 1)])
    return df


# ---------------------------------------------------------------------------
# sales.csv
# ---------------------------------------------------------------------------


def _category_month_factor(month: int) -> np.ndarray:
    """Relative demand per category for a calendar month (1-12)."""
    return np.array(
        [CATEGORY_WEIGHT[c] * CATEGORY_MONTH[c][month - 1] for c in CATEGORIES]
    )


def _daily_intensity(days: pd.DatetimeIndex) -> np.ndarray:
    """Relative order volume per day: trend, weekly, yearly and promo effects."""
    t = np.arange(len(days)) / (len(days) - 1)
    trend = 1.0 + 0.45 * t
    weekly = np.array([0.88, 0.84, 0.88, 0.95, 1.08, 1.30, 1.17])[days.day_of_week]
    doy = days.day_of_year.to_numpy()
    yearly = (
        1.0
        + 0.35 * np.exp(-(((doy - 352) / 18.0) ** 2))
        + 0.12 * np.exp(-(((doy - 325) / 12.0) ** 2))
        - 0.12 * np.exp(-(((doy - 25) / 20.0) ** 2))
    )
    category = np.array([_category_month_factor(m).sum() for m in days.month])
    promo = np.array([PROMO_DAYS.get(iso(d), (1.0, 0.0, ""))[0] for d in days])
    return trend * weekly * yearly * category / category.mean() * promo


def _pick_customers(
    rng: Rng, signup: np.ndarray, cum_weight: np.ndarray, day: np.datetime64, k: int
) -> np.ndarray:
    """Pick ``k`` customers who had signed up by ``day`` (weighted by loyalty)."""
    n_eligible = max(int(np.searchsorted(signup, day, side="right")), 1)
    target = rng.random(k) * cum_weight[n_eligible - 1]
    idx = np.searchsorted(cum_weight, target, side="left")
    return np.minimum(idx, n_eligible - 1)


def _pick_stores(
    rng: Rng, cust_region: np.ndarray, day: str, stores: pd.DataFrame
) -> np.ndarray:
    """Store index per order: usually a store in the customer's region."""
    is_open = (stores["opened"] <= day).to_numpy()
    size = stores["size_sqm"].to_numpy(float) * is_open
    store_region = stores["region"].to_numpy()
    out = np.empty(len(cust_region), dtype=int)
    local = rng.random(len(cust_region)) < 0.85
    for i, region in enumerate(cust_region):
        w = size * (store_region == region) if local[i] else size
        out[i] = rng.choice(len(size), p=w / w.sum())
    return out


def _product_probs(day: str, month: int) -> np.ndarray:
    """Probability of each product on a given day (launched products only)."""
    cat_factor = dict(zip(CATEGORIES, _category_month_factor(month), strict=True))
    launched = np.array([p.launch_date <= day for p in PRODUCTS])
    pop = np.array([p.popularity for p in PRODUCTS]) * launched
    cats = np.array([p.category for p in PRODUCTS])
    probs = np.zeros(len(PRODUCTS))
    for cat in CATEGORIES:
        mask = cats == cat
        probs[mask] = cat_factor[cat] * pop[mask] / pop[mask].sum()
    return probs / probs.sum()


def _line_quantities(rng: Rng, categories: np.ndarray) -> np.ndarray:
    """Quantity per order line, with rare bulk orders."""
    qty = np.empty(len(categories), dtype=int)
    for cat in CATEGORIES:
        mask = categories == cat
        qty[mask] = rng.choice(np.arange(1, 7), mask.sum(), p=QUANTITY_PROBS[cat])
    bulk = np.isin(categories, BULK_CATEGORIES) & (rng.random(len(qty)) < 0.003)
    qty[bulk] = rng.integers(10, 26, bulk.sum())
    return qty


def _line_discounts(rng: Rng, promo_kind: np.ndarray, month: np.ndarray) -> np.ndarray:
    """Discount per line: deeper on promo days and in December."""
    normal = rng.choice(DISCOUNTS, len(month), p=[0.72, 0.12, 0.11, 0.05])
    promo = rng.choice(DISCOUNTS, len(month), p=[0.25, 0.15, 0.25, 0.35])
    december = rng.choice(DISCOUNTS, len(month), p=[0.6, 0.15, 0.15, 0.10])
    is_promo = np.isin(promo_kind, ["black_friday", "summer"])
    return np.where(is_promo, promo, np.where(month == 12, december, normal))


def _simulate_orders(
    rng: Rng, customers: pd.DataFrame, stores: pd.DataFrame
) -> pd.DataFrame:
    """Simulate orders day by day; one row per order line."""
    days = pd.date_range(SALES_START, SALES_END, freq="D")
    intensity = _daily_intensity(days)
    lines_per_order = np.array([1, 2, 3])
    lines_p = np.array([0.72, 0.20, 0.08])
    scale = 20_000 / (intensity.sum() * (lines_per_order * lines_p).sum())
    n_orders = rng.poisson(intensity * scale)
    signup = customers["signup_date"].to_numpy().astype("datetime64[D]")
    cum_weight = np.cumsum(rng.gamma(0.8, 1.0, len(customers)))
    cust_region = customers["region"].to_numpy()
    t_frac = np.arange(len(days)) / (len(days) - 1)
    keys = ("order", "day", "cust", "store", "chan", "prod")
    rows: dict[str, list[Any]] = {k: [] for k in keys}
    order_no = 0
    for i, day in enumerate(days):
        k = int(n_orders[i])
        if k == 0:
            continue
        day_s = iso(day)
        _, online_boost, _ = PROMO_DAYS.get(day_s, (1.0, 0.0, ""))
        cust = _pick_customers(rng, signup, cum_weight, day.to_datetime64(), k)
        store = _pick_stores(rng, cust_region[cust], day_s, stores)
        p_online = min(0.32 + 0.16 * t_frac[i] + online_boost, 1.0)
        chan = np.where(rng.random(k) < p_online, "online", "store")
        probs = _product_probs(day_s, day.month)
        n_lines = rng.choice(lines_per_order, k, p=lines_p)
        for j in range(k):
            order_no += 1
            picked = rng.choice(len(PRODUCTS), n_lines[j], replace=False, p=probs)
            for prod in picked:
                rows["order"].append(order_no)
                rows["day"].append(day_s)
                rows["cust"].append(cust[j])
                rows["store"].append(store[j])
                rows["chan"].append(chan[j])
                rows["prod"].append(prod)
    return pd.DataFrame(rows)


def make_sales(rng: Rng, customers: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    """Order lines 2023-01-01..2024-12-31 with trend and seasonality."""
    sim = _simulate_orders(rng, customers, stores)
    prod = [PRODUCTS[i] for i in sim["prod"]]
    category = np.array([p.category for p in prod])
    price = np.array([p.unit_price for p in prod])
    month = pd.to_datetime(sim["day"]).dt.month.to_numpy()
    promo_kind = np.array([PROMO_DAYS.get(d, (1.0, 0.0, ""))[2] for d in sim["day"]])
    qty = _line_quantities(rng, category)
    discount = _line_discounts(rng, promo_kind, month)
    store_ids = stores["store_id"].to_numpy()[sim["store"]]
    df = pd.DataFrame(
        {
            "order_id": [f"O{n:06d}" for n in sim["order"]],
            "order_date": sim["day"],
            "customer_id": customers["customer_id"].to_numpy()[sim["cust"]],
            "store_id": store_ids,
            "region": stores["region"].to_numpy()[sim["store"]],
            "channel": sim["chan"],
            "product_id": [p.product_id for p in prod],
            "product": [p.product for p in prod],
            "category": category,
            "unit_price": price,
            "quantity": qty,
            "discount": discount,
            "revenue": np.round(price * qty * (1 - discount), 2),
        }
    )
    return df.sort_values(["order_date", "order_id"], kind="stable").reset_index(
        drop=True
    )


# ---------------------------------------------------------------------------
# sales_raw.csv (messy)
# ---------------------------------------------------------------------------

MISSING_TOKENS = ("", "N/A", "-")


def _messy_date(d: str, style: int) -> str:
    """Format an ISO date in one of three styles."""
    dt = datetime.strptime(d, "%Y-%m-%d")
    if style == 0:
        return d
    if style == 1:
        return dt.strftime("%d/%m/%Y")
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def _messy_region(region: str, style: int) -> str:
    """Return one of several inconsistent spellings of a region."""
    variants = (region.lower(), region.upper(), f" {region} ", f"{region}  ")
    return variants[style]


def _messy_product(name: str, style: int) -> str:
    """Add stray spaces to a product name."""
    if style == 0:
        return f"  {name}"
    if style == 1:
        return f"{name} "
    return name.replace(" ", "  ", 1)


def _pick(rng: Rng, n: int, frac: float) -> np.ndarray:
    """Random row positions, about ``frac`` of ``n``."""
    return np.sort(rng.choice(n, round(n * frac), replace=False))


def make_sales_raw(
    rng: Rng, sales: pd.DataFrame, n_rows: int = 1200
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Messy copy of a sales sample; returns the frame and injected-issue counts."""
    n_dup = round(n_rows * 0.03)
    base_idx = np.sort(rng.choice(len(sales), n_rows - n_dup, replace=False))
    df = sales.iloc[base_idx].reset_index(drop=True).astype(str)
    n = len(df)
    report: dict[str, int] = {}
    styles = rng.choice(3, n, p=[0.6, 0.25, 0.15])
    df["order_date"] = [
        _messy_date(d, s) for d, s in zip(df["order_date"], styles, strict=True)
    ]
    report["date_dd_mm_yyyy"] = int((styles == 1).sum())
    report["date_month_name"] = int((styles == 2).sum())
    price = sales["unit_price"].to_numpy()[base_idx]
    df["unit_price"] = [f"${p:,.2f}" for p in price]
    for col, frac, fn, n_styles in (
        ("region", 0.22, _messy_region, 4),
        ("product", 0.08, _messy_product, 3),
    ):
        idx = _pick(rng, n, frac)
        style = rng.integers(0, n_styles, len(idx))
        df.loc[idx, col] = [
            fn(v, int(s)) for v, s in zip(df.loc[idx, col], style, strict=True)
        ]
        report[f"{col}_messy_text"] = len(idx)
    bad_qty = rng.choice(n, 10, replace=False)
    df.loc[bad_qty[:6], "quantity"] = [str(v) for v in rng.integers(-3, 0, 6)]
    df.loc[bad_qty[6:], "quantity"] = ["999", "1000", "500", "250"]
    report["quantity_negative"] = 6
    report["quantity_absurd"] = 4
    for col, frac in (
        ("customer_id", 0.02),
        ("region", 0.015),
        ("channel", 0.015),
        ("discount", 0.02),
        ("unit_price", 0.008),
    ):
        candidates = np.setdiff1d(np.arange(n), bad_qty)
        idx = np.sort(rng.choice(candidates, round(n * frac), replace=False))
        df.loc[idx, col] = rng.choice(MISSING_TOKENS, len(idx))
        report[f"missing_{col}"] = len(idx)
    dup_src = rng.choice(n, n_dup, replace=False)
    positions = np.concatenate([np.arange(n), dup_src + rng.uniform(0.1, 30, n_dup)])
    rows = pd.concat([df, df.iloc[dup_src]], ignore_index=True)
    df = rows.iloc[np.argsort(positions, kind="stable")].reset_index(drop=True)
    report["exact_duplicate_rows"] = n_dup
    return df, report


# ---------------------------------------------------------------------------
# sales_sample.xlsx / .parquet
# ---------------------------------------------------------------------------


def _normalize_zip_bytes(data: bytes) -> bytes:
    """Rewrite an OOXML zip with fixed timestamps so it is byte-stable."""
    src = zipfile.ZipFile(io.BytesIO(data))
    buf = io.BytesIO()
    stamp = re.compile(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*(</dcterms:)")
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            content = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                content = stamp.sub(
                    rb"\g<1>" + FIXED_DOC_TIME.encode() + rb"\g<2>", content
                )
            new = zipfile.ZipInfo(info.filename, date_time=ZIP_DATE_TIME)
            new.compress_type = zipfile.ZIP_DEFLATED
            new.external_attr = 0o644 << 16
            dst.writestr(new, content)
    return buf.getvalue()


def write_sales_samples(sales: pd.DataFrame, out: Path, n: int = 500) -> list[Path]:
    """First ``n`` sales rows as Excel and Parquet with a real date column."""
    sample = sales.head(n).copy()
    sample["order_date"] = pd.to_datetime(sample["order_date"])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl", datetime_format="YYYY-MM-DD") as xw:
        sample.to_excel(xw, sheet_name="sales", index=False)
    xlsx = out / "sales_sample.xlsx"
    xlsx.write_bytes(_normalize_zip_bytes(buf.getvalue()))
    parquet = out / "sales_sample.parquet"
    sample.to_parquet(parquet, index=False, engine="pyarrow")
    return [xlsx, parquet]


# ---------------------------------------------------------------------------
# houses.csv
# ---------------------------------------------------------------------------

# name: (share, log premium, sqft elasticity, size factor, distance km,
#        school mean, oldest year, newest year, pool rate)
NEIGHBORHOODS: dict[str, tuple[float, ...]] = {
    "Old Town": (0.10, 0.10, 0.45, 0.85, 1.6, 6.0, 1905, 1960, 0.03),
    "Downtown": (0.12, 0.20, 0.40, 0.70, 0.9, 5.5, 1955, 2023, 0.02),
    "Riverside": (0.13, 0.25, 0.80, 1.05, 4.0, 7.5, 1950, 2015, 0.10),
    "Lakeview": (0.10, 0.42, 1.15, 1.30, 7.5, 8.5, 1975, 2023, 0.30),
    "Oak Hill": (0.12, 0.33, 1.00, 1.25, 9.0, 9.0, 1980, 2022, 0.22),
    "Maple Grove": (0.15, 0.05, 0.65, 1.05, 11.0, 7.0, 1985, 2023, 0.12),
    "Westfield": (0.15, -0.12, 0.50, 0.95, 13.5, 5.0, 1960, 2010, 0.06),
    "Cedar Park": (0.13, -0.25, 0.35, 0.90, 16.0, 4.0, 1990, 2023, 0.05),
}


def _house_features(rng: Rng, n: int) -> pd.DataFrame:
    """Draw the observable house features."""
    names = list(NEIGHBORHOODS)
    params = np.array([NEIGHBORHOODS[k] for k in names])
    nb = rng.choice(len(names), n, p=params[:, 0])
    p = params[nb]
    sqft = np.clip(np.exp(rng.normal(np.log(1750 * p[:, 3]), 0.33)), 550, 6500)
    bedrooms = np.clip(np.round(sqft / 620 + rng.normal(0, 0.6, n)), 1, 7)
    bath_raw = 0.5 + bedrooms * 0.45 + sqft / 2400 + rng.normal(0, 0.35, n)
    bathrooms = np.clip(np.round(bath_raw * 2) / 2, 1.0, 5.5)
    sold = pd.Timestamp("2022-01-03") + pd.to_timedelta(
        rng.integers(0, 1093, n), unit="D"
    )
    year = np.floor(rng.uniform(p[:, 6], p[:, 7] + 1)).astype(int)
    year = np.minimum(year, sold.year.to_numpy() - 1)
    dist = np.clip(p[:, 4] + rng.normal(0, 1.2, n), 0.2, None)
    lot = np.exp(rng.normal(np.log(2200 + 650 * dist), 0.35))
    age = 2024 - year
    cond_shift = -0.02 * age + rng.normal(0, 1.0, n)
    condition = np.digitize(cond_shift, [-2.4, -1.4, 0.0, 1.0]) + 1
    garage = np.clip(np.round(rng.normal(1.6 - 1.4 * (dist < 1.5), 0.8)), 0, 3)
    pool_p = np.clip(p[:, 8] * (sqft / 2000), 0, 0.6)
    school = np.clip(np.round(p[:, 5] + rng.normal(0, 1.1, n)), 1, 10)
    return pd.DataFrame(
        {
            "neighborhood": np.array(names)[nb],
            "sqft": np.round(sqft / 10).astype(int) * 10,
            "bedrooms": bedrooms.astype(int),
            "bathrooms": bathrooms,
            "year_built": year,
            "lot_sqft": np.round(lot / 10).astype(int) * 10,
            "garage_spaces": garage.astype(int),
            "has_pool": (rng.random(n) < pool_p).astype(int),
            "condition": condition.astype(int),
            "distance_to_center_km": np.round(dist, 1),
            "school_rating": school.astype(int),
            "sold_date": sold.strftime("%Y-%m-%d"),
        }
    )


def _house_log_price(df: pd.DataFrame, noise: np.ndarray) -> np.ndarray:
    """Hidden log-price model with non-linear effects and an interaction."""
    names = list(NEIGHBORHOODS)
    params = np.array([NEIGHBORHOODS[k] for k in names])
    nb = df["neighborhood"].map({k: i for i, k in enumerate(names)}).to_numpy()
    premium, elasticity = params[nb, 1], params[nb, 2]
    sqft = df["sqft"].to_numpy(float)
    age = 2024 - df["year_built"].to_numpy(float)
    cond = df["condition"].to_numpy()
    cond_effect = np.array([0.0, -0.32, -0.14, 0.0, 0.07, 0.16])[cond]
    years = (pd.to_datetime(df["sold_date"]) - pd.Timestamp("2022-01-01")).dt.days
    return (
        12.85
        + premium
        + elasticity * np.log(sqft / 1800)
        + 0.05 * (df["bathrooms"].to_numpy() - 2)
        + 0.035 * df["garage_spaces"].to_numpy()
        + 0.08 * df["has_pool"].to_numpy()
        + cond_effect
        - 0.009 * age
        + 0.00009 * age**2
        + 0.07 * (age < 5)
        + 0.02 * (df["school_rating"].to_numpy() - 6)
        + 0.1 * (df["school_rating"].to_numpy() >= 8)
        - 0.01 * df["distance_to_center_km"].to_numpy()
        + 0.05 * np.log(df["lot_sqft"].to_numpy() / 6000)
        + 0.04 * years.to_numpy() / 365.25
        + noise
    )


def make_houses(rng: Rng, n: int = 3000) -> pd.DataFrame:
    """House sales with a non-linear price model, outliers and missing values."""
    df = _house_features(rng, n)
    price = np.exp(_house_log_price(df, rng.normal(0, 0.12, n)))
    outliers = rng.choice(n, 8, replace=False)
    price[outliers[:5]] *= rng.uniform(2.2, 3.0, 5)
    price[outliers[5:]] *= rng.uniform(0.35, 0.5, 3)
    df["price"] = (np.round(price / 500) * 500).astype(int)
    for col in ("lot_sqft", "school_rating"):
        idx = rng.choice(n, round(n * 0.03), replace=False)
        df[col] = df[col].astype("Int64")
        df.loc[idx, col] = pd.NA
    df = df.sort_values("sold_date", kind="stable").reset_index(drop=True)
    df.insert(0, "house_id", [f"H{i:04d}" for i in range(1, n + 1)])
    return df


# ---------------------------------------------------------------------------
# web_traffic.csv
# ---------------------------------------------------------------------------

CAMPAIGNS = (
    ("2022-03-14", 5, 2.6),
    ("2022-09-06", 4, 2.2),
    ("2023-02-20", 6, 2.4),
    ("2023-06-12", 3, 3.0),
    ("2023-10-02", 5, 2.3),
    ("2024-04-08", 4, 2.8),
    ("2024-09-16", 7, 2.1),
)


def _ar1(rng: Rng, n: int, phi: float, sigma: float) -> np.ndarray:
    """AR(1) noise series."""
    eps = rng.normal(0, sigma, n)
    out = np.empty(n)
    out[0] = eps[0]
    for i in range(1, n):
        out[i] = phi * out[i - 1] + eps[i]
    return out


def make_web_traffic(rng: Rng) -> pd.DataFrame:
    """Daily site traffic with trend, seasonality, campaigns and gaps."""
    days = pd.date_range("2022-01-01", "2024-12-31", freq="D")
    n = len(days)
    t = np.arange(n) / 365.25
    weekly = np.array([1.06, 1.09, 1.07, 1.03, 0.96, 0.86, 0.93])[days.day_of_week]
    doy = days.day_of_year.to_numpy()
    yearly = (
        1.0
        + 0.07 * np.cos(2 * np.pi * (doy - 15) / 365.25)
        + 0.22 * np.exp(-(((doy - 335) / 20.0) ** 2))
    )
    campaign = np.ones(n)
    spend = np.round(rng.normal(420, 60, n) * (1 + 0.15 * t), 2)
    for start, length, lift in CAMPAIGNS:
        i0 = days.get_loc(pd.Timestamp(start))
        decay = lift ** (0.75 ** np.arange(length + 4))
        campaign[i0 : i0 + length + 4] *= decay
        spend[i0 : i0 + length] += rng.uniform(2500, 4500, length)
    level = 3100 * np.exp(0.17 * t)
    drift = np.cumsum(rng.normal(0, 0.004, n))  # slow random-walk level changes
    noise = np.exp(_ar1(rng, n, 0.6, 0.05) + drift - drift.mean())
    visits = level * weekly * yearly * campaign * noise
    visits *= 1 + 0.00004 * (spend - 420)
    visits = np.round(visits).astype(int)
    unique = np.round(visits * rng.uniform(0.71, 0.79, n)).astype(int)
    signup_rate = 0.022 + 0.004 * (campaign > 1.2)
    bounce = np.clip(rng.normal(0.43 + 0.08 * (campaign > 1.2), 0.025), 0.2, 0.8)
    df = pd.DataFrame(
        {
            "date": days.strftime("%Y-%m-%d"),
            "visits": pd.array(visits, dtype="Int64"),
            "unique_visitors": unique,
            "signups": rng.binomial(unique, signup_rate),
            "bounce_rate": np.round(bounce, 3),
            "marketing_spend": np.round(spend, 2),
        }
    )
    gaps = rng.choice(np.arange(30, n - 30), 5, replace=False)
    df.loc[gaps, "visits"] = pd.NA
    return df


# ---------------------------------------------------------------------------
# reviews.csv
# ---------------------------------------------------------------------------

# Phrase groups per aspect: (subjects, positive, negative, neutral predicates).
# A sentence is "<subject> <predicate>."; an empty subject means a full sentence.
# Every sentence carries an anchor word of its aspect, so topic models can find it.
PhraseGroup = tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...], tuple[str, ...]]
ASPECTS: dict[str, tuple[PhraseGroup, ...]] = {
    "quality": (
        (
            (
                "The quality",
                "Build quality",
                "The overall quality",
                "The quality of the {item}",
            ),
            (
                "is excellent",
                "is top notch",
                "is {i}impressive",
                "is much better than I expected",
                "is {i}good for the price",
            ),
            (
                "is {i}poor",
                "is not what I expected",
                "is {i}disappointing",
                "is not good at all",
                "is awful for the price",
            ),
            ("is okay", "is average", "is decent but nothing special"),
        ),
        (
            ("The material", "The material quality"),
            ("feels {i}premium", "feels solid and well made", "looks great"),
            ("feels {i}cheap", "feels flimsy", "scratches easily"),
            ("feels fine",),
        ),
        (
            ("",),
            (
                "Premium quality, nothing feels cheap.",
                "{I}high quality materials.",
                "Well made with great attention to detail.",
                "Not cheap quality at all.",
            ),
            (
                "Poor quality materials.",
                "Cheap quality, looks nothing like the photos.",
                "Badly made and the quality is sloppy.",
                "The {item} arrived scratched, poor quality control.",
            ),
            (),
        ),
    ),
    "delivery": (
        (
            ("Delivery", "Shipping", "The delivery"),
            (
                "was {i}fast",
                "was quicker than promised",
                "took only two days",
                "was right on time",
                "was {i}quick",
            ),
            (
                "was {i}slow",
                "took {n} days",
                "was a nightmare",
                "took forever",
                "was {i}late",
            ),
            ("took about a week", "was as expected", "was fine"),
        ),
        (
            ("The package", "The delivery"),
            (
                "arrived {i}quickly",
                "arrived early and well packaged",
                "arrived in perfect condition",
                "arrived the next day",
            ),
            (
                "arrived damaged",
                "arrived late and the box was crushed",
                "arrived a week after the promised date",
                "arrived with parts missing",
                "was left in the rain by the driver",
            ),
            ("arrived on the expected date",),
        ),
        (
            ("",),
            (
                "Fast shipping and the package was well packed.",
                "Shipped the next day with accurate tracking.",
                "The delivery driver was friendly and on time.",
            ),
            (
                "Never received any shipping updates.",
                "The delivery driver left it at the wrong address.",
                "Shipping took way longer than promised.",
            ),
            (),
        ),
    ),
    "price": (
        (
            ("The price", "The price point"),
            (
                "is {i}reasonable",
                "is hard to beat",
                "is great for what you get",
                "is lower than in stores",
            ),
            (
                "is {i}high for what it is",
                "is way too high",
                "is not justified",
                "is a rip-off",
            ),
            ("is fair", "is a bit high but okay"),
        ),
        (
            ("",),
            (
                "{I}good value for money.",
                "Worth every penny.",
                "Great value for the money.",
                "Lower price than in stores and just as good.",
                "You can't beat this price.",
                "Excellent value, worth the money.",
            ),
            (
                "Not worth the money.",
                "Overpriced for what it is.",
                "Way too expensive, not worth the price.",
                "Not worth it.",
                "A complete waste of money.",
                "You can find better for half the price.",
                "Not worth the price at all.",
            ),
            ("Decent value for the money.",),
        ),
    ),
    "service": (
        (
            ("Customer service", "The support team", "The seller", "Customer support"),
            (
                "was {i}helpful",
                "replied within an hour",
                "was friendly and fixed my issue",
                "sorted out a replacement quickly",
                "went above and beyond",
            ),
            (
                "never replied to my emails",
                "was {i}rude and unhelpful",
                "kept me on hold for an hour",
                "refused to replace it",
                "ignored my refund request",
            ),
            ("answered eventually", "was polite but slow"),
        ),
        (
            ("",),
            (
                "Great customer service when I had a question.",
                "The seller processed my refund the same day.",
            ),
            (
                "Still waiting for my refund after three weeks.",
                "Terrible customer service, avoid this seller.",
            ),
            (),
        ),
    ),
    "durability": (
        (
            ("It", "Mine", "This one"),
            (
                "is still going strong after {n} months",
                "has lasted {n} months of daily use",
                "shows no signs of wear after months",
                "is sturdy and built to last",
            ),
            (
                "broke after {n} weeks",
                "wore out after a month",
                "fell apart after a few uses",
                "broke within days",
            ),
            ("seems sturdy so far, but it is too early to say how long it will last",),
        ),
        (
            ("",),
            ("{I}durable, it has lasted for months.", "Sturdy and built to last."),
            (
                "Cheaply made, it broke within days.",
                "Durability is terrible, it broke after a month.",
                "The {item} broke on the second use.",
            ),
            (),
        ),
    ),
    "battery": (
        (
            ("The battery", "Battery life", "The battery life"),
            (
                "is {i}amazing",
                "lasts all day",
                "easily lasts {n} hours",
                "is much better than advertised",
                "is {i}impressive",
            ),
            (
                "drains {i}fast",
                "barely lasts {n} hours",
                "is {i}disappointing",
                "died after a few months",
                "is much worse than advertised",
            ),
            ("is about as advertised", "is okay"),
        ),
        (
            ("",),
            (
                "The battery charges fast and holds the charge.",
                "Holds a battery charge for days.",
            ),
            (
                "The battery won't hold a charge anymore.",
                "The battery takes forever to charge.",
                "Needs a battery charge twice a day.",
            ),
            (),
        ),
    ),
    "size_fit": (
        (
            ("The fit", "The sizing", "The size"),
            (
                "is perfect",
                "is true to size",
                "is {i}comfortable",
                "matches the size chart",
            ),
            (
                "is completely off",
                "is way too tight",
                "is way too loose",
                "does not match the size chart",
                "runs two sizes small",
            ),
            ("is a little loose but okay", "is slightly snug"),
        ),
        (
            ("",),
            (
                "Fits {i}well, true to size.",
                "Perfect fit and true to size.",
                "Fits like a glove, great size.",
            ),
            (
                "Runs {i}small, the size is wrong.",
                "Way too tight a fit around the shoulders.",
                "Too large even in a small size.",
                "Had to send it back for a bigger size.",
            ),
            ("I'd order one size up.",),
        ),
    ),
    "ease_of_use": (
        (
            ("Setup", "The setup"),
            (
                "was {i}easy",
                "took five minutes",
                "was quick and painless",
                "was {i}simple",
            ),
            ("was {i}confusing", "took hours", "was a nightmare", "was {i}frustrating"),
            ("took a while but worked",),
        ),
        (
            ("The instructions", "The setup instructions"),
            ("are clear and easy to follow", "are {i}helpful"),
            ("are useless", "are {i}confusing", "are missing key steps"),
            ("are okay",),
        ),
        (
            ("",),
            (
                "Easy to use, even for my parents.",
                "{I}easy to set up and use.",
                "Simple and easy to use.",
            ),
            (
                "Hard to use, nothing about the setup is intuitive.",
                "Not easy to use at all.",
                "Took hours to set up and get working.",
            ),
            ("Not hard to use once you learn it.",),
        ),
    ),
}
# How often each aspect is mentioned when a product supports it.
ASPECT_WEIGHT = {
    "quality": 1.0,
    "delivery": 0.7,
    "price": 0.9,
    "service": 0.5,
    "durability": 1.3,
    "battery": 2.6,
    "size_fit": 2.6,
    "ease_of_use": 1.7,
}
TONE_INDEX = {"pos": 1, "neg": 2, "neu": 3}
INTENSIFIERS = ("", "", "really ", "very ", "super ", "extremely ", "so ", "quite ")
OPENERS = (
    "Bought this for my {who}.",
    "Ordered this as a gift.",
    "This is my second one.",
    "Bought it during the sale.",
    "I've been using it for {n} weeks now.",
    "Replaced my old one with this.",
)
CLOSERS = {
    "pos": (
        "Would buy again.",
        "Highly recommend!",
        "Five stars.",
        "Love it!",
        "Very happy with this purchase.",
        "Would definitely recommend it to friends.",
    ),
    "neg": (
        "Would not recommend.",
        "Never again.",
        "Returning it.",
        "Do not buy.",
        "Very disappointed.",
        "Avoid.",
    ),
    "neu": ("It does the job.", "It's okay.", "Not bad, not great."),
}
TITLES = {
    "pos": (
        "Love it",
        "Great value",
        "Exactly as described",
        "Highly recommend",
        "Five stars",
        "Better than expected",
        "Solid purchase",
        "Very happy",
    ),
    "neg": (
        "Disappointed",
        "Not worth it",
        "Waste of money",
        "Broke quickly",
        "Never again",
        "Poor quality",
        "Avoid",
    ),
    "neu": ("It's okay", "Average", "Does the job", "Mixed feelings", "Decent"),
}
SHOUTS = {
    "pos": ("LOVE IT!!!", "BEST PURCHASE EVER!!!"),
    "neg": ("NEVER AGAIN!!!", "DO NOT BUY!!!", "TOTAL WASTE OF MONEY!!!"),
}
CONTRASTS = ("But", "However,", "That said,", "On the other hand,")
TYPOS = {
    "received": "recieved",
    "definitely": "definately",
    "quality": "qualty",
    "Delivery": "Delivary",
    "the": "teh",
    "disappointed": "dissapointed",
    "recommend": "recomend",
    "battery": "batery",
    "really": "realy",
    "comfortable": "confortable",
    "arrived": "arived",
    "expensive": "expencive",
}
WHO = ("son", "daughter", "wife", "husband", "mom", "dad", "office", "partner")
# Cut points of a standard normal latent score (J-shaped rating distribution).
RATING_CUTS = (-1.175, -0.806, -0.44, 0.202)


def _fill(rng: Rng, template: str, item: str) -> str:
    """Fill the placeholders of one phrase template."""
    intens = str(rng.choice(INTENSIFIERS))
    text = template.format(
        i=intens,
        I=intens.capitalize(),
        item=item,
        n=int(rng.integers(2, 13)),
        who=str(rng.choice(WHO)),
    )
    return text[0].upper() + text[1:]


def _aspect_sentence(rng: Rng, aspect: str, tone: str, item: str) -> str:
    """One sentence about one aspect in the given tone (pos/neg/neu)."""
    col = TONE_INDEX[tone]
    groups = [g for g in ASPECTS[aspect] if g[col]]
    group = groups[int(rng.integers(len(groups)))]
    text = f"{rng.choice(group[0])} {rng.choice(group[col])}".strip()
    if not text.endswith((".", "!", "?")):
        text += "."
    return _fill(rng, text, item)


def _review_tones(rng: Rng, rating: int, k: int) -> tuple[list[str], str]:
    """Tone per aspect sentence plus the overall tone of the text."""
    overall = "pos" if rating >= 4 else "neg" if rating <= 2 else "neu"
    if overall != "neu" and rng.random() < 0.06:
        overall = "neg" if overall == "pos" else "pos"  # mis-clicked rating
    if overall == "neu":
        tones = ["pos", "neg"] if k >= 2 else ["neu"]
        tones += ["neu"] * (k - len(tones))
        return list(rng.permutation(tones)), overall
    other = "neg" if overall == "pos" else "pos"
    tones = [overall] * k
    mixed_p = 0.45 if rating in (2, 4) else 0.12
    if k >= 2 and rng.random() < mixed_p:
        tones[int(rng.integers(1, k))] = str(rng.choice([other, "neu"]))
    return tones, overall


def _review_text(rng: Rng, product: Product, rating: int) -> tuple[str, str]:
    """Compose a review title and body from aspect phrase banks."""
    k = int(rng.choice([1, 2, 3], p=[0.3, 0.45, 0.25]))
    weights = np.array([ASPECT_WEIGHT[a] for a in product.aspects])
    aspects = rng.choice(product.aspects, k, replace=False, p=weights / weights.sum())
    tones, overall = _review_tones(rng, rating, k)
    parts: list[str] = []
    if rng.random() < 0.3:
        parts.append(_fill(rng, str(rng.choice(OPENERS)), product.item))
    for idx, (aspect, tone) in enumerate(zip(aspects, tones, strict=True)):
        sentence = _aspect_sentence(rng, str(aspect), tone, product.item)
        if idx > 0 and tone != tones[0] and "neu" not in (tone, tones[0]):
            sentence = f"{rng.choice(CONTRASTS)} {sentence[0].lower()}{sentence[1:]}"
        parts.append(sentence)
    if rng.random() < 0.55:
        parts.append(str(rng.choice(CLOSERS[overall])))
    if overall in SHOUTS and rng.random() < 0.035:
        parts.append(str(rng.choice(SHOUTS[overall])))
    return str(rng.choice(TITLES[overall])), " ".join(parts)


def _add_text_noise(rng: Rng, text: str) -> str:
    """Inject typos, HTML entities, odd whitespace and line breaks."""
    if rng.random() < 0.06:
        words = [w for w in TYPOS if re.search(rf"\b{w}\b", text)]
        if words:
            w = str(rng.choice(words))
            text = re.sub(rf"\b{w}\b", TYPOS[w], text, count=1)
    if rng.random() < 0.05 and " and " in text:
        text = text.replace(" and ", " &amp; ", 1)
    if rng.random() < 0.02 and "'" in text:
        text = text.replace("'", "&#39;")
    if rng.random() < 0.015:
        text = text.upper()
    roll = rng.random()
    if roll < 0.04:
        text = text.replace(". ", ".  ")
    elif roll < 0.07:
        text = f"  {text} "
    elif roll < 0.08:
        text = text.replace(". ", ".\n", 1)
    return text


def make_reviews(rng: Rng, sales: pd.DataFrame, n: int = 3000) -> pd.DataFrame:
    """Product reviews with ratings, compositional text and realistic noise."""
    counts = sales["product_id"].value_counts()
    weights = np.array([counts.get(p.product_id, 0) for p in PRODUCTS], float)
    picks = rng.choice(len(PRODUCTS), n, p=weights / weights.sum())
    bias = np.array([PRODUCTS[i].rating_bias for i in picks])
    latent = rng.normal(0, 1, n) + bias
    ratings = np.digitize(latent, RATING_CUTS) + 1
    rows = []
    end = date(2024, 12, 31)
    for idx, rating in zip(picks, ratings, strict=True):
        prod = PRODUCTS[idx]
        start = max(date.fromisoformat(prod.launch_date), date(2022, 12, 25))
        start += timedelta(days=7)
        when = start + timedelta(days=int(rng.integers(0, (end - start).days + 1)))
        title, body = _review_text(rng, prod, int(rating))
        title = "" if rng.random() < 0.015 else title
        rows.append(
            (
                prod.product_id,
                prod.product,
                prod.category,
                int(rating),
                title,
                _add_text_noise(rng, body),
                when.isoformat(),
            )
        )
    cols = ["product_id", "product", "category", "rating", "title", "text"]
    df = pd.DataFrame(rows, columns=[*cols, "review_date"])
    df["sentiment"] = np.select(
        [df["rating"] >= 4, df["rating"] <= 2], ["positive", "negative"], "neutral"
    )
    df = df.sort_values("review_date", kind="stable").reset_index(drop=True)
    df.insert(0, "review_id", [f"R{i:05d}" for i in range(1, n + 1)])
    return df


# ---------------------------------------------------------------------------
# sensors.csv and readings.txt
# ---------------------------------------------------------------------------

SENSORS = {
    "S1": (22.0, 2.5, 2.1),
    "S2": (24.5, 3.0, 2.7),
    "S3": (21.0, 2.0, 1.9),
    "S4": (26.0, 2.2, 3.1),
}


def _sensor_frame(rng: Rng, sid: str, ts: pd.DatetimeIndex) -> pd.DataFrame:
    """Readings of one sensor: daily cycle, drift (S3), wear (S4)."""
    base, amp, vib = SENSORS[sid]
    n = len(ts)
    hours = ts.hour.to_numpy() + ts.minute.to_numpy() / 60
    days = np.arange(n) / 144
    temp = base + amp * np.sin(2 * np.pi * (hours - 9) / 24) + _ar1(rng, n, 0.8, 0.2)
    if sid == "S3":
        temp += 0.35 * days
    humidity = 55 - 1.6 * (temp - base) + _ar1(rng, n, 0.9, 0.6)
    vibration = vib * np.exp(rng.normal(0, 0.15, n))
    if sid == "S4":
        vibration *= 1 + 0.6 * np.clip(days - 10.5, 0, None)
    return pd.DataFrame(
        {
            "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%S"),
            "sensor_id": sid,
            "temperature_c": temp,
            "humidity_pct": np.clip(humidity, 15, 95),
            "vibration_mm_s": vibration,
        }
    )


def make_sensors(rng: Rng) -> pd.DataFrame:
    """Four sensors, 10-minute readings over 14 days, with spikes and gaps."""
    ts = pd.date_range("2024-05-01", periods=14 * 144, freq="10min")
    df = pd.concat([_sensor_frame(rng, s, ts) for s in SENSORS], ignore_index=True)
    df = df.sort_values(["timestamp", "sensor_id"], kind="stable").reset_index(
        drop=True
    )
    n = len(df)
    spikes = rng.choice(n, round(n * 0.01), replace=False)
    half = len(spikes) // 2
    df.loc[spikes[:half], "temperature_c"] += rng.uniform(9, 18, half)
    df.loc[spikes[half:], "vibration_mm_s"] *= rng.uniform(3, 5, len(spikes) - half)
    temp, vib = df["temperature_c"], df["vibration_mm_s"]
    df["status"] = np.select(
        [(vib >= 11.2) | (temp >= 42), (vib >= 4.5) | (temp >= 33)],
        ["fail", "warn"],
        "ok",
    )
    for col, digits in (
        ("temperature_c", 2),
        ("humidity_pct", 1),
        ("vibration_mm_s", 2),
    ):
        df[col] = df[col].round(digits)
    cols = ["temperature_c", "humidity_pct", "vibration_mm_s"]
    cells = rng.choice(n * 3, round(n * 0.01), replace=False)
    for cell in cells:
        df.loc[cell // 3, cols[cell % 3]] = np.nan
    return df


def make_readings(rng: Rng) -> str:
    """About 40 temperature readings, one per line, with invalid lines."""
    values = 21.0 + 1.5 * np.sin(np.arange(40) / 6) + rng.normal(0, 0.4, 40)
    lines = [f"{v:.1f}" for v in values]
    for pos, bad in ((11, "error"), (23, ""), (34, "n/a")):
        lines.insert(pos, bad)
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# ab_test.csv
# ---------------------------------------------------------------------------


def make_ab_test(rng: Rng, n: int = 10_000) -> pd.DataFrame:
    """A/B test of a new checkout page; treatment lifts conversion."""
    group = rng.choice(["control", "treatment"], n)
    device = rng.choice(["mobile", "desktop", "tablet"], n, p=[0.56, 0.34, 0.10])
    country = rng.choice(
        ["US", "UK", "DE", "FR", "CA", "AU", "IN"],
        n,
        p=[0.40, 0.15, 0.12, 0.10, 0.10, 0.08, 0.05],
    )
    device_mult = pd.Series(device).map(
        {"mobile": 0.82, "desktop": 1.28, "tablet": 0.95}
    )
    base = np.where(group == "treatment", 0.115, 0.10)
    p = base * device_mult.to_numpy() / 0.9837
    converted = (rng.random(n) < p).astype(int)
    revenue = np.where(converted == 1, np.exp(rng.normal(3.55, 0.65, n)), 0.0)
    time_on_page = rng.gamma(2.2, 34.0, n) + 6 * (group == "treatment")
    time_on_page += 45 * converted + 12 * (device == "desktop")
    return pd.DataFrame(
        {
            "user_id": [f"U{i:05d}" for i in range(1, n + 1)],
            "group": group,
            "device": device,
            "country": country,
            "converted": converted,
            "revenue": np.round(revenue, 2),
            "time_on_page_s": np.round(time_on_page, 1),
        }
    )


# ---------------------------------------------------------------------------
# logs/app.log
# ---------------------------------------------------------------------------

LOG_USERS = (
    "ana.silva@example.com",
    "james.okafor@example.com",
    "mei.chen@example.org",
    "lucas.martin@example.net",
    "priya.nair@example.com",
    "tom.becker@example.org",
    "sara.haddad@example.com",
    "diego.ramos@example.net",
)
LOG_IPS = (
    "10.0.3.17",
    "10.0.3.42",
    "192.168.1.24",
    "192.168.1.88",
    "172.16.4.9",
    "203.0.113.45",
    "198.51.100.23",
)
# (method, path template, typical duration in ms, share of requests)
ENDPOINTS = (
    ("GET", "/api/v1/products?page={p}", 40, 0.3),
    ("GET", "/api/v1/products/P0{pid:02d}", 25, 0.25),
    ("POST", "/api/v1/predict", 90, 0.25),
    ("GET", "/api/v1/reports/2024-0{m}", 180, 0.1),
    ("GET", "/health", 3, 0.1),
)
ENDPOINT_SHARE = [e[3] for e in ENDPOINTS]


class LogWriter:
    """Accumulate log lines with a monotonically increasing clock."""

    def __init__(self, rng: Rng, start: datetime) -> None:
        self.rng = rng
        self.now = start
        self.lines: list[str] = []

    def emit(self, level: str, component: str, message: str, gap: float) -> None:
        """Advance the clock by about ``gap`` seconds and add one line."""
        step = float(self.rng.exponential(gap)) + 0.001
        self.now += timedelta(seconds=round(step, 3))
        stamp = (
            self.now.strftime("%Y-%m-%d %H:%M:%S")
            + f",{self.now.microsecond // 1000:03d}"
        )
        self.lines.append(f"{stamp} {level} [{component}] {message}")

    def raw(self, line: str) -> None:
        """Add a continuation line (e.g. a traceback)."""
        self.lines.append(line)


def _log_status(rng: Rng, method: str, path: str) -> int:
    """HTTP status code for one request."""
    if path == "/health":
        return 200
    if method == "POST":
        codes, probs = (
            (201, 400, 401, 422, 429, 500),
            (0.82, 0.05, 0.02, 0.05, 0.03, 0.03),
        )
    else:
        codes = (200, 304, 400, 401, 404, 429, 500)
        probs = (0.82, 0.04, 0.02, 0.02, 0.05, 0.03, 0.02)
    return int(rng.choice(codes, p=probs))


def _log_request(log: LogWriter) -> None:
    """One HTTP request line, sometimes slow or failing."""
    rng = log.rng
    method, path, ms, _ = ENDPOINTS[int(rng.choice(len(ENDPOINTS), p=ENDPOINT_SHARE))]
    path = path.format(
        p=int(rng.integers(1, 4)),
        pid=int(rng.integers(1, 31)),
        m=int(rng.integers(1, 7)),
    )
    status = _log_status(rng, method, path)
    duration = int(ms * float(rng.lognormal(0, 0.5))) + 1
    if status == 500:
        duration += int(rng.integers(800, 2500))
    level = "ERROR" if status >= 500 else "WARNING" if status == 429 else "INFO"
    user = str(rng.choice(LOG_USERS)) if path != "/health" else "-"
    ip = str(rng.choice(LOG_IPS))
    msg = f"{ip} {method} {path} {status} {duration}ms user={user}"
    log.emit(level, "api", msg, 110.0)
    if duration > 1500 and status < 500:
        slow = f"Slow request: {method} {path} took {duration}ms"
        log.emit("WARNING", "api", slow, 0.01)


def _log_pipeline_run(log: LogWriter, run: int) -> None:
    """One batch run of the sales pipeline."""
    rng = log.rng
    run_id = f"run-{run:04d}"
    log.emit(
        "INFO", "pipeline", f"Starting pipeline {run_id} config=data/config.json", 30
    )
    for name, rows in (
        ("sales.csv", 20000),
        ("customers.csv", 5000),
        ("products.csv", 30),
    ):
        secs = rows / 40000 + float(rng.uniform(0.02, 0.3))
        log.emit(
            "INFO", "loader", f"Loaded {rows} rows from {name} in {secs:.2f}s", 0.6
        )
    missing = int(rng.integers(0, 40))
    if missing:
        log.emit(
            "WARNING",
            "validator",
            f"{missing} rows with missing customer_id in sales_raw.csv",
            0.3,
        )
    log.emit(
        "INFO", "cleaner", f"Dropped {int(rng.integers(20, 50))} duplicate rows", 0.4
    )
    if rng.random() < 0.25:
        log.emit(
            "ERROR",
            "db",
            "OperationalError: database is locked "
            f"(attempt 1/3), retrying in {int(rng.choice([1, 2, 4]))}s",
            0.8,
        )
    if rng.random() < 0.12:
        log.emit("ERROR", "loader", "Failed to parse data/reports/2024-04.csv", 0.2)
        log.raw("Traceback (most recent call last):")
        log.raw('  File "pipeline/loader.py", line 58, in load_report')
        log.raw("    df = pd.read_csv(path, usecols=EXPECTED_COLUMNS)")
        log.raw(
            "ValueError: Usecols do not match columns, columns expected but not "
            "found: ['quantity']"
        )
    auc = float(rng.uniform(0.81, 0.85))
    secs = float(rng.uniform(1.5, 4.0))
    log.emit(
        "INFO",
        "model",
        f"Trained LogisticRegression in {secs:.2f}s roc_auc={auc:.3f}",
        2,
    )
    if auc < 0.82:
        log.emit("WARNING", "model", f"roc_auc {auc:.3f} below threshold 0.820", 0.1)
    log.emit(
        "INFO",
        "exporter",
        f"Wrote report to output/report_{log.now:%Y%m%d_%H%M}.csv",
        0.5,
    )
    log.emit("INFO", "pipeline", f"Finished {run_id} status=success", 0.2)


def make_app_log(rng: Rng, n_lines: int = 500) -> str:
    """Realistic pipeline and API log (~500 lines)."""
    log = LogWriter(rng, datetime(2024, 5, 1, 8, 0, 0))
    run = 0
    while len(log.lines) < n_lines:
        if rng.random() < 0.025:
            run += 1
            _log_pipeline_run(log, run)
        elif rng.random() < 0.03:
            log.emit(
                "DEBUG", "cache", f"Cache hit ratio {rng.uniform(0.6, 0.95):.2f}", 20
            )
        else:
            _log_request(log)
    return "\n".join(log.lines[:n_lines]) + "\n"


# ---------------------------------------------------------------------------
# reports/, config.json, customers.json, text files
# ---------------------------------------------------------------------------

REPORT_COLUMNS = [
    "order_id",
    "order_date",
    "store_id",
    "product",
    "category",
    "quantity",
    "revenue",
]
REPORT_COLUMNS_ALT = [
    "order_date",
    "order_id",
    "store_id",
    "category",
    "product",
    "revenue",
    "quantity",
]


def make_reports(rng: Rng, sales: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Six monthly extracts for 2024-01..2024-06; April has another column order."""
    out = {}
    for month in range(1, 7):
        key = f"2024-{month:02d}"
        pool = sales[sales["order_date"].str.startswith(key)]
        size = int(rng.integers(46, 56))
        idx = np.sort(rng.choice(len(pool), size, replace=False))
        cols = REPORT_COLUMNS_ALT if month == 4 else REPORT_COLUMNS
        out[key] = pool.iloc[idx][cols].reset_index(drop=True)
    return out


def make_config() -> dict[str, Any]:
    """A small, realistic pipeline configuration."""
    return {
        "project": "sales-pipeline",
        "version": "1.4.0",
        "input": {
            "sales": "data/sales.csv",
            "customers": "data/customers.csv",
            "products": "data/products.csv",
            "stores": "data/stores.csv",
            "reports_dir": "data/reports/",
        },
        "output": {"dir": "output/", "format": "csv", "overwrite": False},
        "columns": [
            "order_id",
            "order_date",
            "customer_id",
            "store_id",
            "product_id",
            "quantity",
            "unit_price",
            "discount",
            "revenue",
        ],
        "date_columns": ["order_date"],
        "thresholds": {
            "min_quantity": 1,
            "max_quantity": 50,
            "max_discount": 0.2,
            "max_missing_fraction": 0.05,
            "churn_probability": 0.5,
        },
        "cleaning": {
            "drop_duplicates": True,
            "strip_whitespace": True,
            "na_values": ["", "N/A", "-"],
            "date_formats": ["%Y-%m-%d", "%d/%m/%Y", "%B %d, %Y"],
        },
        "model": {
            "type": "logistic_regression",
            "target": "churned",
            "test_size": 0.25,
            "random_state": 42,
            "params": {"C": 1.0, "max_iter": 1000},
        },
        "logging": {"level": "INFO", "file": "data/logs/app.log"},
        "retry": {"attempts": 3, "backoff_seconds": [1, 2, 4]},
    }


FIRST_NAMES = (
    "Ana",
    "James",
    "Mei",
    "Lucas",
    "Priya",
    "Tom",
    "Sara",
    "Diego",
    "Fatima",
    "Noah",
    "Yuki",
    "Olivia",
    "Kwame",
    "Elena",
    "Omar",
    "Grace",
    "Mateo",
    "Hannah",
    "Ravi",
    "Chloe",
)
LAST_NAMES = (
    "Silva",
    "Okafor",
    "Chen",
    "Martin",
    "Nair",
    "Becker",
    "Haddad",
    "Ramos",
    "Khan",
    "Miller",
    "Tanaka",
    "Brown",
    "Mensah",
    "Petrova",
    "Farouk",
    "Kim",
    "Lopez",
    "Schmidt",
    "Patel",
    "Dubois",
)
STREETS = ("Maple Ave", "Oak St", "Lakeshore Dr", "Main St", "Elm St", "Park Blvd")
TAGS = ("newsletter", "loyalty", "vip", "mobile_app", "referral", "student")


def make_customers_json(
    rng: Rng, customers: pd.DataFrame, sales: pd.DataFrame, n: int = 20
) -> dict[str, Any]:
    """Nested customer records whose orders come from sales.csv."""
    cities = stores_frame().groupby("region")["city"].apply(list).to_dict()
    head = customers.head(n)
    orders = (
        sales[sales["customer_id"].isin(head["customer_id"])]
        .groupby(["customer_id", "order_id", "order_date"], as_index=False)
        .agg(items=("quantity", "sum"), amount=("revenue", "sum"))
    )
    records = []
    for i, row in enumerate(head.itertuples(index=False)):
        first, last = FIRST_NAMES[i], LAST_NAMES[i]
        mine = orders[orders["customer_id"] == row.customer_id].head(5)
        record: dict[str, Any] = {
            "customer_id": row.customer_id,
            "name": f"{first} {last}",
            "email": f"{first.lower()}.{last.lower()}@example.com",
            "signup_date": row.signup_date,
            "plan": row.plan,
            "address": {
                "street": f"{int(rng.integers(10, 990))} {rng.choice(STREETS)}",
                "city": str(rng.choice(cities[row.region])),
                "region": row.region,
                "postal_code": f"{int(rng.integers(10000, 99999))}",
            },
            "tags": sorted(
                str(t) for t in rng.choice(TAGS, int(rng.integers(0, 4)), replace=False)
            ),
            "orders": [
                {
                    "order_id": o.order_id,
                    "date": o.order_date,
                    "items": int(o.items),
                    "amount": round(float(o.amount), 2),
                }
                for o in mine.itertuples(index=False)
            ],
        }
        if i in (4, 13):
            del record["address"]["postal_code"]
        if i == 9:
            record["phone"] = None
        elif i % 3 == 0:
            record["phone"] = (
                f"+1-555-{int(rng.integers(100, 999))}-{int(rng.integers(1000, 9999))}"
            )
        records.append(record)
    return {"exported_at": "2025-01-02T06:00:00Z", "count": n, "customers": records}


MESSY_NAMES = (
    "  josé  GARCÍA ",
    "ZOË o'brien",
    "françois   dupont",
    "Björk Guðmundsdóttir  ",
    " anna-lena MÜLLER",
    "SØREN kierkegaard",
    "  mei chen",
    "José García",
    "renée   O'Connor ",
    "ÇAĞLA yılmaz",
    "  łukasz nowak",
    "maría  josé  fernández",
    "Zoë O'Brien",
    "jean-luc PICARD   ",
    "  émile zola",
    "NGUYỄN văn an",
    "aoife ní bhriain",
    "  Ana  Silva  ",
    "o'neill, PATRICK",
    "Dvořák antonín",
)
LATIN1_ROWS = (
    ("supplier_id", "supplier", "city", "country", "since"),
    ("SUP01", "Café Müller GmbH", "Köln", "Germany", "2015"),
    ("SUP02", "Textiles Señora", "Málaga", "Spain", "2017"),
    ("SUP03", "Maison Lefèvre", "Besançon", "France", "2012"),
    ("SUP04", "Nordic Gear AB", "Malmö", "Sweden", "2019"),
    ("SUP05", "Relógios Açores", "São Paulo", "Brazil", "2020"),
    ("SUP06", "Zürcher Papier AG", "Zürich", "Switzerland", "2011"),
    ("SUP07", "Éditions Genève", "Genève", "Switzerland", "2016"),
    ("SUP08", "Montréal Électronique", "Montréal", "Canada", "2018"),
    ("SUP09", "Reykjavík Ullar", "Reykjavík", "Iceland", "2021"),
    ("SUP10", "Bogotá Café Co.", "Bogotá", "Colombia", "2014"),
    ("SUP11", "Göteborg Sport", "Göteborg", "Sweden", "2022"),
    ("SUP12", "Ñandú Outdoor", "Asunción", "Paraguay", "2023"),
)


def make_messy_names() -> str:
    """Names with odd spacing, casing and accents; two use decomposed (NFD) form."""
    lines = list(MESSY_NAMES)
    for pos in (7, 12):
        lines[pos] = unicodedata.normalize("NFD", lines[pos])
    return "\n".join(lines) + "\n"


def make_latin1_csv() -> bytes:
    """A supplier list encoded in latin-1 (ISO-8859-1)."""
    text = "\n".join(",".join(row) for row in LATIN1_ROWS) + "\n"
    return text.encode("latin-1")


# ---------------------------------------------------------------------------
# shop.db
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE stores (
    store_id TEXT PRIMARY KEY,
    city TEXT NOT NULL,
    region TEXT NOT NULL,
    size_sqm INTEGER NOT NULL,
    opened TEXT NOT NULL
);
CREATE TABLE products (
    product_id TEXT PRIMARY KEY,
    product TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_cost REAL NOT NULL,
    unit_price REAL NOT NULL,
    launch_date TEXT NOT NULL
);
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    signup_date TEXT NOT NULL,
    age INTEGER,
    region TEXT,
    plan TEXT,
    contract TEXT,
    payment_method TEXT,
    has_autopay INTEGER,
    tenure_months INTEGER,
    monthly_charges REAL,
    total_charges REAL,
    support_tickets INTEGER,
    logins_last_30d INTEGER,
    avg_session_minutes REAL,
    churned INTEGER
);
CREATE TABLE orders (
    line_id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL,
    order_date TEXT NOT NULL,
    customer_id TEXT NOT NULL REFERENCES customers (customer_id),
    store_id TEXT NOT NULL REFERENCES stores (store_id),
    channel TEXT NOT NULL,
    product_id TEXT NOT NULL REFERENCES products (product_id),
    unit_price REAL NOT NULL,
    quantity INTEGER NOT NULL,
    discount REAL NOT NULL,
    revenue REAL NOT NULL
);
CREATE INDEX idx_orders_date ON orders (order_date);
CREATE INDEX idx_orders_customer ON orders (customer_id);
"""


def _records(df: pd.DataFrame) -> list[tuple[Any, ...]]:
    """Rows as Python tuples with NaN mapped to None."""
    obj = df.astype(object).where(df.notna(), None)
    return [tuple(r) for r in obj.itertuples(index=False)]


def write_sqlite(
    path: Path,
    stores: pd.DataFrame,
    products: pd.DataFrame,
    customers: pd.DataFrame,
    sales: pd.DataFrame,
) -> Path:
    """Write shop.db with primary and foreign keys."""
    path.unlink(missing_ok=True)
    orders = sales.drop(columns=["region", "product", "category"])
    orders.insert(0, "line_id", np.arange(1, len(orders) + 1))
    con = sqlite3.connect(path)
    try:
        con.executescript(SCHEMA)
        for name, df in (
            ("stores", stores),
            ("products", products),
            ("customers", customers),
            ("orders", orders),
        ):
            marks = ",".join("?" * df.shape[1])
            con.executemany(f"INSERT INTO {name} VALUES ({marks})", _records(df))
        con.commit()
        con.execute("VACUUM")
    finally:
        con.close()
    return path


# ---------------------------------------------------------------------------
# api/ fixtures
# ---------------------------------------------------------------------------

API_BASE = "https://api.example.com/v1"


def _product_ratings(reviews: pd.DataFrame) -> dict[str, tuple[float, int]]:
    """Mean rating and review count per product."""
    agg = reviews.groupby("product_id")["rating"].agg(["mean", "count"])
    return {k: (round(float(r["mean"]), 1), int(r["count"])) for k, r in agg.iterrows()}


def _api_products(rng: Rng, reviews: pd.DataFrame) -> list[dict[str, Any]]:
    """Product objects as an e-commerce API would return them."""
    ratings = _product_ratings(reviews)
    items = []
    for p in PRODUCTS:
        stock = int(rng.integers(0, 250)) if rng.random() > 0.1 else 0
        rating, count = ratings.get(p.product_id, (None, 0))
        items.append(
            {
                "id": p.product_id,
                "name": p.product,
                "category": p.category,
                "price": {"amount": p.unit_price, "currency": "USD"},
                "in_stock": stock > 0,
                "stock": stock,
                "rating": {"average": rating, "count": count},
                "launch_date": p.launch_date,
                "url": f"{API_BASE}/products/{p.product_id}",
            }
        )
    return items


def _api_pages(products: list[dict[str, Any]], per_page: int = 10) -> list[dict]:
    """Split products into paginated API responses."""
    total = len(products)
    pages = []
    n_pages = -(-total // per_page)
    for page in range(1, n_pages + 1):
        nxt = f"{API_BASE}/products?page={page + 1}&per_page={per_page}"
        pages.append(
            {
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": n_pages,
                "next": nxt if page < n_pages else None,
                "data": products[(page - 1) * per_page : page * per_page],
            }
        )
    return pages


WEATHER_CODES = (
    (0, "Clear sky"),
    (2, "Partly cloudy"),
    (3, "Overcast"),
    (61, "Light rain"),
    (63, "Moderate rain"),
)


def make_weather(rng: Rng) -> dict[str, Any]:
    """A 48-hour forecast response with nested hourly records."""
    start = datetime(2024, 5, 1, 0, 0)
    hourly = []
    for h in range(48):
        t = start + timedelta(hours=h)
        temp = 14 + 6 * np.sin(2 * np.pi * (t.hour - 9) / 24) + rng.normal(0, 0.6)
        rain_p = int(np.clip(20 + 60 * (24 <= h < 34) + rng.normal(0, 8), 0, 100))
        code, text = WEATHER_CODES[min(rain_p // 20, 4)]
        hourly.append(
            {
                "time": t.strftime("%Y-%m-%dT%H:%M"),
                "temperature_c": round(float(temp), 1),
                "feels_like_c": round(float(temp - rng.uniform(0.5, 2.5)), 1),
                "humidity_pct": int(
                    np.clip(70 - 2 * (temp - 14) + rain_p / 5, 20, 100)
                ),
                "precipitation_mm": round(float(max(0.0, (rain_p - 50) / 25)), 1),
                "precipitation_probability": rain_p,
                "wind": {
                    "speed_kmh": round(float(rng.uniform(5, 28)), 1),
                    "direction_deg": int(rng.integers(0, 360)),
                },
                "condition": {"code": code, "text": text},
            }
        )
    temps = [h["temperature_c"] for h in hourly]
    return {
        "location": {
            "name": "Chicago",
            "country": "US",
            "latitude": 41.88,
            "longitude": -87.63,
            "timezone": "America/Chicago",
        },
        "generated_at": "2024-04-30T23:00:00-05:00",
        "units": {
            "temperature": "°C",
            "precipitation": "mm",
            "wind_speed": "km/h",
        },
        "current": {k: hourly[0][k] for k in ("time", "temperature_c", "condition")},
        "daily": [
            {
                "date": iso(start + timedelta(days=d)),
                "min_c": min(temps[d * 24 : (d + 1) * 24]),
                "max_c": max(temps[d * 24 : (d + 1) * 24]),
            }
            for d in range(2)
        ],
        "hourly": hourly,
    }


def make_error_429() -> dict[str, Any]:
    """A rate-limit error body."""
    return {
        "status": 429,
        "error": "rate_limit_exceeded",
        "message": "Too many requests. Limit is 60 requests per minute.",
        "retry_after": 30,
        "limit": 60,
        "remaining": 0,
        "reset_at": "2024-05-01T12:01:00Z",
        "request_id": "req_7f3a9c2e41b8",
    }


CITY_COORDS = {
    "Chicago": (41.8781, -87.6298),
    "Minneapolis": (44.9778, -93.265),
    "Detroit": (42.3314, -83.0458),
    "Houston": (29.7604, -95.3698),
    "Atlanta": (33.749, -84.388),
    "Miami": (25.7617, -80.1918),
    "New York": (40.7128, -74.006),
    "Boston": (42.3601, -71.0589),
    "Philadelphia": (39.9526, -75.1652),
    "Seattle": (47.6062, -122.3321),
    "San Francisco": (37.7749, -122.4194),
    "Denver": (39.7392, -104.9903),
}


def make_users(rng: Rng) -> list[dict[str, Any]]:
    """A plain JSON list of user objects with nested address and company."""
    cities = list(CITY_COORDS)
    users = []
    for i in range(10):
        first, last = FIRST_NAMES[i + 10], LAST_NAMES[i + 10]
        city = str(rng.choice(cities))
        users.append(
            {
                "id": i + 1,
                "name": f"{first} {last}",
                "username": f"{first.lower()}{last[0].lower()}",
                "email": f"{first.lower()}.{last.lower()}@example.org",
                "active": bool(rng.random() > 0.2),
                "roles": ["admin", "analyst"] if i == 0 else ["analyst"],
                "address": {
                    "city": city,
                    "zipcode": f"{int(rng.integers(10000, 99999))}",
                    "geo": {"lat": CITY_COORDS[city][0], "lng": CITY_COORDS[city][1]},
                },
                "company": {"name": f"{last} Analytics", "department": "Data"},
                "created_at": f"2023-{i + 1:02d}-1{i % 9}T09:30:00Z",
            }
        )
    return users


def _stars(rating: float) -> str:
    """Render a rating as stars (half stars allowed)."""
    full = int(rating)
    half = rating - full >= 0.5
    return "★" * full + ("½" if half else "") + "☆" * (5 - full - half)


def make_catalog_html(api_products: list[dict[str, Any]]) -> str:
    """A small product catalog page with a table and product cards."""
    rows, cards = [], []
    for i, p in enumerate(api_products[:12]):
        name = html.escape(p["name"])
        price = p["price"]["amount"]
        slug = re.sub(r"[^a-z0-9]+", "-", p["name"].lower()).strip("-")
        href = f"/products/{p['id'].lower()}-{slug}"
        rating = p["rating"]["average"] or 0.0
        stock = "In stock" if p["in_stock"] else "Out of stock"
        rows.append(
            f'      <tr data-id="{p["id"]}"><td>{p["id"]}</td><td>{name}</td>'
            f'<td>{p["category"]}</td><td class="price">${price:,.2f}</td>'
            f"<td>{stock}</td></tr>"
        )
        old = (
            f'\n        <span class="price-old">${price * 1.25:,.2f}</span>'
            if i % 4 == 1
            else ""
        )
        cards.append(
            f'    <article class="product-card" data-product-id="{p["id"]}">\n'
            f'      <h2 class="product-name"><a href="{href}">{name}</a></h2>\n'
            f'      <p class="category">{p["category"]}</p>\n'
            f'      <div class="pricing">\n'
            f'        <span class="price">${price:,.2f}</span>{old}\n'
            f"      </div>\n"
            f'      <span class="rating" data-rating="{rating}" '
            f'title="{rating} out of 5">{_stars(rating)}</span>\n'
            f'      <span class="reviews">({p["rating"]["count"]} reviews)</span>\n'
            f'      <p class="stock {"in" if p["in_stock"] else "out"}">{stock}</p>\n'
            f"    </article>"
        )
    nl = "\n"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Maple &amp; Finch Market | Product catalog</title>
  <link rel="stylesheet" href="/static/catalog.css">
</head>
<body>
  <header>
    <h1>Product catalog</h1>
    <nav><a href="/">Home</a> | <a href="/catalog?page=1" class="active">Catalog</a>
      | <a href="/cart">Cart (0)</a></nav>
  </header>
  <main>
  <section id="price-list">
    <h2>Price list</h2>
    <table id="products" class="price-table">
      <thead>
        <tr><th>ID</th><th>Product</th><th>Category</th><th>Price</th><th>Stock</th></tr>
      </thead>
      <tbody>
{nl.join(rows)}
      </tbody>
    </table>
  </section>
  <section id="featured" class="cards">
{nl.join(cards)}
  </section>
  <nav class="pagination">
    <span class="current">1</span>
    <a href="/catalog?page=2" rel="next">Next &raquo;</a>
  </nav>
  </main>
  <footer><p>&copy; 2024 Maple &amp; Finch Market Prices in USD.</p></footer>
</body>
</html>
"""


def write_api_fixtures(rng: Rng, out: Path, reviews: pd.DataFrame) -> list[Path]:
    """Write every file in ``api/``."""
    api = out / "api"
    products = _api_products(rng, reviews)
    paths = [
        write_json(api / f"products_page_{pg['page']}.json", pg)
        for pg in _api_pages(products)
    ]
    paths.append(write_json(api / "weather_forecast.json", make_weather(rng)))
    paths.append(write_json(api / "error_429.json", make_error_429()))
    paths.append(write_json(api / "users.json", make_users(rng)))
    paths.append(write_text(api / "catalog.html", make_catalog_html(products)))
    return paths


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def generate_all(out: Path) -> list[Path]:
    """Generate every dataset into ``out``; return the files written."""
    out.mkdir(parents=True, exist_ok=True)
    rngs = make_rngs()
    stores = stores_frame()
    products = products_frame()
    customers = make_customers(rngs["customers"])
    sales = make_sales(rngs["sales"], customers, stores)
    sales_raw, _ = make_sales_raw(rngs["sales_raw"], sales)
    reviews = make_reviews(rngs["reviews"], sales)
    paths = [
        write_csv(stores, out / "stores.csv"),
        write_csv(products, out / "products.csv"),
        write_csv(customers, out / "customers.csv"),
        write_csv(sales, out / "sales.csv"),
        write_csv(sales_raw, out / "sales_raw.csv"),
        *write_sales_samples(sales, out),
        write_csv(make_houses(rngs["houses"]), out / "houses.csv"),
        write_csv(make_web_traffic(rngs["web_traffic"]), out / "web_traffic.csv"),
        write_csv(reviews, out / "reviews.csv"),
        write_csv(make_sensors(rngs["sensors"]), out / "sensors.csv"),
        write_text(out / "readings.txt", make_readings(rngs["readings"])),
        write_csv(make_ab_test(rngs["ab_test"]), out / "ab_test.csv"),
        write_text(out / "logs" / "app.log", make_app_log(rngs["logs"])),
    ]
    for name, df in make_reports(rngs["reports"], sales).items():
        paths.append(write_csv(df, out / "reports" / f"{name}.csv"))
    paths.append(write_json(out / "config.json", make_config()))
    paths.append(
        write_json(
            out / "customers.json",
            make_customers_json(rngs["customers_json"], customers, sales),
        )
    )
    paths.append(write_text(out / "messy_names.txt", make_messy_names()))
    latin1 = out / "legacy_latin1.csv"
    latin1.write_bytes(make_latin1_csv())
    paths.append(latin1)
    paths.append(write_sqlite(out / "shop.db", stores, products, customers, sales))
    paths.extend(write_api_fixtures(rngs["api"], out, reviews))
    return sorted(paths)


def write_zip(out: Path, files: list[Path], zip_path: Path) -> Path:
    """Zip ``files`` under a ``data/`` root with fixed timestamps (byte-stable)."""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    rel = sorted(f.relative_to(out).as_posix() for f in files)
    dirs = sorted(
        {"/".join(r.split("/")[:i]) for r in rel for i in range(1, r.count("/") + 1)}
    )
    with zipfile.ZipFile(zip_path, "w") as zf:
        root = zipfile.ZipInfo("data/", date_time=ZIP_DATE_TIME)
        root.external_attr = (0o40755 << 16) | 0x10
        zf.writestr(root, b"")
        for d in dirs:
            info = zipfile.ZipInfo(f"data/{d}/", date_time=ZIP_DATE_TIME)
            info.external_attr = (0o40755 << 16) | 0x10
            zf.writestr(info, b"")
        for r in rel:
            info = zipfile.ZipInfo(f"data/{r}", date_time=ZIP_DATE_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, (out / r).read_bytes(), compresslevel=9)
    return zip_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line options."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help=f"output directory (default {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--zip", type=Path, default=None, help="also write the learner zip to this path"
    )
    parser.add_argument(
        "--no-zip", action="store_true", help="never write the zip, even with defaults"
    )
    return parser.parse_args(argv)


def zip_target(out: Path, zip_arg: Path | None, no_zip: bool) -> Path | None:
    """Where to write the zip: ``--zip``, else the default for the default out dir."""
    if no_zip:
        return None
    if zip_arg is not None:
        return zip_arg.resolve()
    return DEFAULT_ZIP if out == DEFAULT_OUT.resolve() else None


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    args = parse_args(argv)
    out = (args.out or DEFAULT_OUT).resolve()
    start = time.perf_counter()
    files = generate_all(out)
    zip_path = zip_target(out, args.zip, args.no_zip)
    if zip_path is not None:
        write_zip(out, files, zip_path)
    total = sum(f.stat().st_size for f in files)
    for f in files:
        print(f"{f.stat().st_size:>10,}  {f.relative_to(out).as_posix()}")
    print(f"{total:>10,}  total in {out} ({len(files)} files)")
    if zip_path is not None:
        print(f"{zip_path.stat().st_size:>10,}  {zip_path}")
    print(f"done in {time.perf_counter() - start:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
