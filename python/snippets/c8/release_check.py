"""Check a running churn service before it takes traffic.

Usage:  python release_check.py URL [--models DIR] [--live URL] [--max-auc-drop X]
    URL     the new copy (the canary), for example http://10.0.0.8:8000
    --live  the copy that serves traffic now: its ROC-AUC is the bar to clear
Exit code 0 when every check passes, 1 otherwise. Needs httpx.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Protocol

from churn_service.model import GOLDEN_FILE, MANIFEST_FILE, file_sha256


class Client(Protocol):
    """httpx.Client and fastapi.testclient.TestClient both fit."""

    def get(self, url: str) -> Any: ...
    def post(self, url: str, *, json: Any) -> Any: ...


def run_checks(
    client: Client,
    models: Path,
    live_info: dict[str, Any] | None = None,
    max_auc_drop: float = 0.01,
) -> list[tuple[str, bool, str]]:
    """Return (check, passed, detail) for each release check."""
    checks = []
    health = client.get("/health")
    checks.append(("health", health.status_code == 200, f"{health.status_code}"))
    if health.status_code != 200:
        return checks

    info = client.get("/model-info").json()
    expected = file_sha256(models / MANIFEST_FILE)
    checks.append(
        ("artifact", info["manifest_sha256"] == expected, info["model_version"])
    )

    cases = json.loads((models / GOLDEN_FILE).read_text())
    body = {"customers": [case["customer"] for case in cases]}
    got = client.post("/predict/batch", json=body).json()["predictions"]
    worst = max(
        abs(g["churn_probability"] - c["churn_probability"])
        for g, c in zip(got, cases, strict=True)
    )
    same = all(
        g["will_churn"] == c["will_churn"] for g, c in zip(got, cases, strict=True)
    )
    detail = f"{len(cases)} cases, max diff {worst:.6f}"
    checks.append(("golden", worst <= 5e-5 and same, detail))

    if live_info is not None:
        new = info["metrics"]["test_roc_auc"]
        old = live_info["metrics"]["test_roc_auc"]
        detail = f"ROC-AUC {new:.4f} vs live {old:.4f}"
        checks.append(("quality", new >= old - max_auc_drop, detail))
    return checks


def main() -> int:
    import httpx  # only this command-line part needs a real HTTP client

    parser = argparse.ArgumentParser(description="Check a new service copy.")
    parser.add_argument("url")
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--live")
    parser.add_argument("--max-auc-drop", type=float, default=0.01)
    args = parser.parse_args()

    live_info = None
    if args.live:
        live_info = httpx.get(f"{args.live}/model-info", timeout=10).json()
    with httpx.Client(base_url=args.url, timeout=10) as client:
        checks = run_checks(client, args.models, live_info, args.max_auc_drop)
    for name, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name:<9} {detail}")
    return 0 if all(passed for _, passed, _ in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
