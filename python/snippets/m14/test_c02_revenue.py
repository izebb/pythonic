import pytest

from c02_revenue import line_revenue


def test_no_discount():
    assert line_revenue(79.99, 3) == pytest.approx(239.97)


def test_ten_percent_discount():
    assert line_revenue(249.0, 3, 0.1) == pytest.approx(672.3)
