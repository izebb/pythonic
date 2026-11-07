"""Fixtures shared by every test file in tests/."""

from pathlib import Path

import pytest

from catalog import Row, parse_catalog


@pytest.fixture(scope="session")
def html() -> str:
    return Path("data/api/catalog.html").read_text(encoding="utf-8")


@pytest.fixture
def rows(html: str) -> list[Row]:
    return parse_catalog(html)
