"""Tests for churn_job.py. They pass fakes, so they never open a file."""

import pytest

from churn_job import churn_job

RECORDS = [
    {"contract": "one-year", "churned": "0"},
    {"contract": "one-year", "churned": "1"},
    {"contract": "two-year", "churned": "0"},
]


def test_rates_per_contract():
    rates = churn_job("any.csv", read=lambda path: RECORDS, log=lambda line: None)
    assert rates == {"one-year": 0.5, "two-year": 0.0}


def test_one_log_line_per_contract():
    lines = []
    churn_job("any.csv", read=lambda path: RECORDS, log=lines.append)
    assert lines == ["one-year: 50.0%", "two-year: 0.0%"]


def test_job_reads_the_path_it_is_given():
    seen = []

    def fake_read(path):
        seen.append(path)
        return RECORDS

    churn_job("data/2024-12.csv", read=fake_read, log=lambda line: None)
    assert seen == ["data/2024-12.csv"]


def test_empty_file_is_an_error():
    with pytest.raises(ValueError, match="empty.csv: no records"):
        churn_job("empty.csv", read=lambda path: [])
