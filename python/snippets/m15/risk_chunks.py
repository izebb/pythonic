# risk_chunks.py: Monte Carlo churn risk for 5,000 customers, in 8 chunks.
import csv
import random
from concurrent.futures import ProcessPoolExecutor


def risk(customer: dict[str, str]) -> float:
    """Share of 300 noisy draws where the risk index exceeds 1.0."""
    rng = random.Random(int(customer["customer_id"][1:]))
    base = (
        0.04 * float(customer["support_tickets"])
        + 0.5 * (customer["contract"] == "month-to-month")
        + 0.01 * float(customer["monthly_charges"])
        - 0.01 * float(customer["tenure_months"])
    )
    hits = sum(base + rng.gauss(0, 0.3) > 1.0 for _ in range(300))
    return hits / 300


def score_chunk(chunk: list[dict[str, str]]) -> list[tuple[str, float]]:
    return [(customer["customer_id"], risk(customer)) for customer in chunk]


def main() -> None:
    with open("data/customers.csv", newline="", encoding="utf-8") as f:
        customers = list(csv.DictReader(f))
    chunk_size = -(-len(customers) // 8)  # ceiling division: 625
    chunks = [
        customers[i : i + chunk_size] for i in range(0, len(customers), chunk_size)
    ]

    with ProcessPoolExecutor(max_workers=4) as pool:
        results = pool.map(score_chunk, chunks)  # one list per chunk, in order
        parallel = sorted(pair for part in results for pair in part)
    sequential = sorted(score_chunk(customers))

    riskiest = sorted(parallel, key=lambda pair: (-pair[1], pair[0]))[:3]
    print("Chunks:", len(chunks), "of", chunk_size)
    print("Riskiest:", [(cid, round(score, 3)) for cid, score in riskiest])
    print("Risk above 0.5:", sum(score > 0.5 for _, score in parallel))
    print("Same as sequential:", parallel == sequential)
    assert parallel == sequential


if __name__ == "__main__":
    main()
