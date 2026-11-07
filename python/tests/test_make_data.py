"""Tests for python/make_data.py: generation, determinism and documented facts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sqlite3
import sys
import zipfile
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "make_data.py"

SALES_COLUMNS = [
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
]


def load_module() -> ModuleType:
    """Import make_data.py from its path."""
    spec = importlib.util.spec_from_file_location("make_data", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["make_data"] = module
    spec.loader.exec_module(module)
    return module


def file_hashes(root: Path) -> dict[str, str]:
    """SHA-256 of every file below ``root``, keyed by relative path."""
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


@pytest.fixture(scope="module")
def make_data() -> ModuleType:
    return load_module()


@pytest.fixture(scope="module")
def run_a(make_data: ModuleType, tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("run_a")
    make_data.main(["--out", str(base / "data"), "--zip", str(base / "data.zip")])
    return base


@pytest.fixture(scope="module")
def data(run_a: Path) -> Path:
    return run_a / "data"


def read_csv(data: Path, name: str, **kwargs: object) -> pd.DataFrame:
    return pd.read_csv(data / name, **kwargs)


def test_deterministic(make_data: ModuleType, run_a: Path, tmp_path: Path) -> None:
    make_data.main(["--out", str(tmp_path / "data"), "--zip", str(tmp_path / "d.zip")])
    first, second = file_hashes(run_a / "data"), file_hashes(tmp_path / "data")
    assert first == second
    assert (run_a / "data.zip").read_bytes() == (tmp_path / "d.zip").read_bytes()


def test_expected_files_and_size(data: Path) -> None:
    names = set(file_hashes(data))
    expected = {
        "stores.csv",
        "products.csv",
        "customers.csv",
        "sales.csv",
        "sales_raw.csv",
        "sales_sample.xlsx",
        "sales_sample.parquet",
        "houses.csv",
        "web_traffic.csv",
        "reviews.csv",
        "sensors.csv",
        "readings.txt",
        "ab_test.csv",
        "logs/app.log",
        "config.json",
        "customers.json",
        "messy_names.txt",
        "legacy_latin1.csv",
        "shop.db",
        *(f"reports/2024-0{m}.csv" for m in range(1, 7)),
        *(f"api/products_page_{p}.json" for p in range(1, 4)),
        "api/weather_forecast.json",
        "api/error_429.json",
        "api/users.json",
        "api/catalog.html",
    }
    assert names == expected
    assert sum(p.stat().st_size for p in data.rglob("*") if p.is_file()) < 15e6


def test_zip_has_data_root(run_a: Path, data: Path) -> None:
    with zipfile.ZipFile(run_a / "data.zip") as zf:
        names = zf.namelist()
        assert all(n.startswith("data/") for n in names)
        assert "data/sales.csv" in names
        assert zf.read("data/sales.csv") == (data / "sales.csv").read_bytes()
        assert {i.date_time for i in zf.infolist()} == {(2025, 1, 1, 0, 0, 0)}


def test_zip_target(make_data: ModuleType, tmp_path: Path) -> None:
    default = make_data.DEFAULT_OUT
    assert make_data.zip_target(default, None, False) == make_data.DEFAULT_ZIP
    assert make_data.zip_target(default, None, True) is None
    assert make_data.zip_target(tmp_path, None, False) is None
    assert make_data.zip_target(tmp_path, tmp_path / "x.zip", False) == (
        tmp_path / "x.zip"
    )


def test_stores_and_products(data: Path) -> None:
    stores = read_csv(data, "stores.csv")
    assert list(stores.columns) == ["store_id", "city", "region", "size_sqm", "opened"]
    assert len(stores) == 12
    assert stores["region"].value_counts().to_dict() == {
        r: 3 for r in ("North", "South", "East", "West")
    }
    products = read_csv(data, "products.csv")
    assert len(products) == 30
    assert products["category"].nunique() == 6
    assert (products["unit_price"] > products["unit_cost"]).all()


def test_customers(data: Path) -> None:
    df = read_csv(data, "customers.csv")
    assert len(df) == 5000
    assert df["customer_id"].is_unique
    assert 0.18 <= df["churned"].mean() <= 0.22
    blank = df["total_charges"].isna()
    assert 8 <= blank.sum() <= 12
    assert (df.loc[blank, "tenure_months"] == 0).all()
    assert set(df["has_autopay"]) == {0, 1}
    assert set(df["contract"]) == {"month-to-month", "one-year", "two-year"}


def test_sales(data: Path) -> None:
    df = read_csv(data, "sales.csv")
    assert list(df.columns) == SALES_COLUMNS
    assert 19_000 <= len(df) <= 21_000
    assert df["order_date"].min() == "2023-01-01"
    assert df["order_date"].max() == "2024-12-31"
    keys = list(zip(df["order_date"], df["order_id"], strict=True))
    assert keys == sorted(keys)
    expected = (df["unit_price"] * df["quantity"] * (1 - df["discount"])).round(2)
    assert (df["revenue"] - expected).abs().max() < 1e-9
    assert set(df["discount"]) <= {0.0, 0.05, 0.1, 0.2}
    customers = read_csv(data, "customers.csv")
    assert df["customer_id"].isin(customers["customer_id"]).all()
    stores = read_csv(data, "stores.csv").set_index("store_id")["region"]
    assert (df["store_id"].map(stores) == df["region"]).all()
    daily = df.groupby("order_date")["revenue"].sum()
    assert len(daily) == 731
    month = pd.to_datetime(df["order_date"]).dt.month
    by_month = df.groupby(month)["revenue"].sum()
    assert by_month[12] > by_month.drop(12).max()


def test_sales_raw(data: Path) -> None:
    raw = read_csv(data, "sales_raw.csv", dtype=str, keep_default_na=False)
    assert list(raw.columns) == SALES_COLUMNS
    assert len(raw) == 1200
    assert raw.duplicated().sum() == 36
    assert raw["unit_price"].str.startswith("$").sum() > 1100
    assert raw["region"].isin(["north", "NORTH", " North "]).any()
    assert raw["order_date"].str.contains("/").any()
    assert raw["order_date"].str.contains(",").any()
    assert (raw["customer_id"].isin(["", "N/A", "-"])).sum() > 0
    qty = pd.to_numeric(raw["quantity"])
    assert (qty < 0).sum() >= 6
    assert (qty >= 250).sum() >= 4


def test_samples_match_sales(data: Path) -> None:
    sales = read_csv(data, "sales.csv").head(500)
    parquet = pd.read_parquet(data / "sales_sample.parquet")
    xlsx = pd.read_excel(data / "sales_sample.xlsx")
    for df in (parquet, xlsx):
        assert len(df) == 500
        assert list(df.columns) == SALES_COLUMNS
        assert df["order_id"].tolist() == sales["order_id"].tolist()
        assert df["revenue"].round(2).tolist() == sales["revenue"].tolist()


def test_houses(data: Path) -> None:
    df = read_csv(data, "houses.csv")
    assert len(df) == 3000
    assert df["neighborhood"].nunique() == 8
    for col in ("lot_sqft", "school_rating"):
        assert 0.02 <= df[col].isna().mean() <= 0.04
    assert (df["bathrooms"] * 2 % 1 == 0).all()
    years = pd.to_datetime(df["sold_date"]).dt.year
    assert years.between(2022, 2024).all()
    assert (df["year_built"] < years).all()


def test_web_traffic(data: Path) -> None:
    df = read_csv(data, "web_traffic.csv")
    assert len(df) == 1096
    dates = pd.to_datetime(df["date"])
    assert (dates.diff().dropna() == pd.Timedelta(days=1)).all()
    assert df["visits"].isna().sum() == 5
    assert df.drop(columns="visits").notna().all().all()


def test_reviews(data: Path) -> None:
    df = read_csv(data, "reviews.csv", keep_default_na=False)
    assert len(df) == 3000
    expected = df["rating"].map(
        {1: "negative", 2: "negative", 3: "neutral", 4: "positive", 5: "positive"}
    )
    assert (df["sentiment"] == expected).all()
    assert df["text"].str.contains("&amp;").any()
    assert df["text"].str.contains("!!!").any()


def test_sensors_and_readings(data: Path) -> None:
    df = read_csv(data, "sensors.csv")
    assert len(df) == 14 * 144 * 4
    assert set(df["sensor_id"]) == {"S1", "S2", "S3", "S4"}
    assert set(df["status"]) == {"ok", "warn", "fail"}
    missing = df[["temperature_c", "humidity_pct", "vibration_mm_s"]].isna().sum()
    assert 0.005 <= missing.sum() / len(df) <= 0.015
    lines = (data / "readings.txt").read_text().splitlines()
    bad = []
    for line in lines:
        try:
            float(line)
        except ValueError:
            bad.append(line)
    assert len(lines) - len(bad) == 40
    assert len(bad) == 3


def test_ab_test(data: Path) -> None:
    df = read_csv(data, "ab_test.csv")
    assert len(df) == 10_000
    rates = df.groupby("group")["converted"].mean()
    assert 0.09 <= rates["control"] <= 0.11
    assert 0.105 <= rates["treatment"] <= 0.125
    assert (df.loc[df["converted"] == 0, "revenue"] == 0).all()
    assert (df.loc[df["converted"] == 1, "revenue"] > 0).all()


def test_log_and_reports(data: Path) -> None:
    lines = (data / "logs" / "app.log").read_text().splitlines()
    assert len(lines) == 500
    assert any(" ERROR [" in line for line in lines)
    assert any(" WARNING [" in line for line in lines)
    cols = [
        pd.read_csv(data / "reports" / f"2024-0{m}.csv").columns for m in range(1, 7)
    ]
    orders = {tuple(c) for c in cols}
    assert len(orders) == 2
    assert {frozenset(c) for c in cols} == {frozenset(cols[0])}


def test_json_and_text_files(data: Path) -> None:
    config = json.loads((data / "config.json").read_text())
    assert config["input"]["sales"] == "data/sales.csv"
    customers = json.loads((data / "customers.json").read_text())
    assert len(customers["customers"]) == 20
    assert all("orders" in c for c in customers["customers"])
    pages = [
        json.loads((data / "api" / f"products_page_{p}.json").read_text())
        for p in (1, 2, 3)
    ]
    assert sum(len(p["data"]) for p in pages) == pages[0]["total"] == 30
    assert pages[-1]["next"] is None and pages[0]["next"]
    assert json.loads((data / "api" / "error_429.json").read_text())["retry_after"] > 0
    raw = (data / "legacy_latin1.csv").read_bytes()
    with pytest.raises(UnicodeDecodeError):
        raw.decode("utf-8")
    assert "Zürich" in raw.decode("latin-1")
    assert "GARCÍA" in (data / "messy_names.txt").read_text(encoding="utf-8")


def test_sqlite(data: Path) -> None:
    con = sqlite3.connect(data / "shop.db")
    try:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master")}
        assert {"customers", "orders", "products", "stores"} <= tables
        n_orders = con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        pk = con.execute("PRAGMA table_info(stores)").fetchall()
    finally:
        con.close()
    assert n_orders == len(read_csv(data, "sales.csv"))
    assert [c[1] for c in pk if c[5]] == ["store_id"]
