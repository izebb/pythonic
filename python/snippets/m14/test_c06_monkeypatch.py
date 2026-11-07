from pathlib import Path

import cleaning
from report import data_dir


def test_quantity_limit_can_change(monkeypatch):
    assert cleaning.is_valid_quantity(50)
    monkeypatch.setattr(cleaning, "MAX_QUANTITY", 10)
    assert not cleaning.is_valid_quantity(50)


def test_limit_is_back_to_normal():
    assert cleaning.MAX_QUANTITY == 100


def test_data_dir_follows_the_environment(monkeypatch):
    monkeypatch.setenv("SALES_DATA_DIR", "/srv/sales")
    assert data_dir() == Path("/srv/sales")
