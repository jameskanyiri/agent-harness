"""HTTP plumbing for the api middleware: URL resolution, auth headers, the call.

Kept separate from `shared.py` so the network call is easy to monkeypatch in
tests. Auth and base URL come from the run's `Context`.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

import httpx

from src.middleware.api_middleware.config import DEFAULT_TIMEOUT

if TYPE_CHECKING:
    from src.context.context import Context


def base_url(context: Context | None) -> str:
    """Product API base URL: `context.api_base_url`, else the API_BASE_URL env var."""
    url = getattr(context, "api_base_url", None) or os.environ.get("API_BASE_URL", "")
    return url.rstrip("/") if url else ""


def resolve_url(context: Context | None, endpoint: str) -> str | None:
    """Full URL for `endpoint`. Absolute http(s) passes through; else join base URL.

    Returns None when no base URL is configured and the endpoint isn't absolute.
    """
    if endpoint.startswith(("http://", "https://")):
        return endpoint
    base = base_url(context)
    if not base:
        return None
    path = endpoint if endpoint.startswith("/") else f"/{endpoint}"
    return f"{base}{path}"


def auth_headers(context: Context | None) -> dict[str, str]:
    """Build request headers from the run's credentials (bearer token / cookie)."""
    headers: dict[str, str] = {"Accept": "application/json"}
    token = getattr(context, "access_token", None)
    cookie = getattr(context, "cookie", None)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if cookie:
        headers["Cookie"] = cookie
    return headers


def call_api(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    payload: dict | None = None,
    params: dict | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> tuple[int, Any, str]:
    """Make the HTTP request and return (status_code, parsed_body, url).

    Body is parsed as JSON when possible, else returned as text. Sync (works
    under both invoke and ainvoke — langgraph runs sync tools in a thread).
    """
    with httpx.Client(timeout=timeout) as client:
        resp = client.request(method, url, headers=headers, json=payload, params=params)
    try:
        body: Any = resp.json()
    except Exception:  # noqa: BLE001 — non-JSON response, fall back to text
        body = resp.text
    return resp.status_code, body, url
