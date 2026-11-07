"""Nightly churn job: churn rate per contract type, with injected I/O."""

import csv
from collections.abc import Callable

type Records = list[dict[str, str]]


def read_csv_records(path: str) -> Records:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def churn_rate_by(records: Records, column: str) -> dict[str, float]:
    groups: dict[str, list[int]] = {}
    for rec in records:
        groups.setdefault(rec[column], []).append(int(rec["churned"]))
    return {key: sum(flags) / len(flags) for key, flags in sorted(groups.items())}


def churn_job(
    path: str = "data/customers.csv",
    *,
    read: Callable[[str], Records] = read_csv_records,
    log: Callable[[str], None] = print,
) -> dict[str, float]:
    records = read(path)
    if not records:
        raise ValueError(f"{path}: no records")
    rates = churn_rate_by(records, "contract")
    for contract, rate in rates.items():
        log(f"{contract}: {rate:.1%}")
    return rates


def main() -> None:
    """The composition root: the real reader and the real logger."""
    churn_job()


if __name__ == "__main__":
    main()
