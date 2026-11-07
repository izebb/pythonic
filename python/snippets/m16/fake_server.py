"""fake_server.py: fake Maple & Finch API and web shop for the mini-project."""

import os
from pathlib import Path

import httpx

API_DIR = Path("data/api")
VALID_KEYS = {"mf_live_7Q2xK9pL4vR8"}
os.environ.setdefault("MAPLE_API_KEY", "mf_live_7Q2xK9pL4vR8")  # stands in for export


def file_response(
    status: int, name: str, content_type: str, **headers: str
) -> httpx.Response:
    body = (API_DIR / name).read_bytes()
    return httpx.Response(
        status, content=body, headers={"Content-Type": content_type, **headers}
    )


def make_maple_server(log: list[str] | None = None) -> httpx.MockTransport:
    """Fake api.example.com and shop.example.com, with realistic failures.

    If you pass a list as `log`, the server appends one line per request:
    the host, the path and whether an Authorization header arrived.
    """
    seen: dict[str, int] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if log is not None:
            auth = "auth" if "authorization" in request.headers else "no-auth"
            log.append(f"{request.url.host} {request.url.path} {auth}")
        key = f"{request.url.host}{request.url.path}?{request.url.params}"
        seen[key] = seen.get(key, 0) + 1
        first = seen[key] == 1
        if request.url.host == "shop.example.com" and request.url.path == "/catalog":
            if first:
                return httpx.Response(502, text="Bad Gateway")
            return file_response(200, "catalog.html", "text/html; charset=utf-8")
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in VALID_KEYS:
            return httpx.Response(401, json={"error": "unauthorized"})
        if request.url.path == "/v1/products":
            page = int(request.url.params.get("page", "1"))
            if page == 2 and first:
                return file_response(
                    429, "error_429.json", "application/json", **{"Retry-After": "30"}
                )
            if page == 3 and first:
                raise httpx.ReadTimeout("read timed out after 10.0s", request=request)
            if 1 <= page <= 3:
                name = f"products_page_{page}.json"
                return file_response(200, name, "application/json")
        return httpx.Response(404, json={"error": "not_found"})

    return httpx.MockTransport(handler)
