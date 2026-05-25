"""Shared request execution + response shaping for the four api tools."""

from __future__ import annotations

import json
from typing import Any

from langchain.tools import ToolRuntime
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.api_middleware.config import (
    API_RESPONSES_PREFIX,
    RESPONSE_OFFLOAD_TOKEN_LIMIT,
)
from src.middleware.api_middleware.http import auth_headers, call_api, resolve_url
from src.middleware.filesystem_middleware.utils import (
    create_file_data,
    estimate_tokens,
    make_preview,
    sanitize_tool_call_id,
)


def _serialize(body: Any) -> str:
    if isinstance(body, (dict, list)):
        return json.dumps(body, default=str, indent=2)
    return str(body)


def _truncate(text: str, limit: int = 1000) -> str:
    return text if len(text) <= limit else text[:limit] + f" …[+{len(text) - limit} chars]"


def _error(message: str, tool_call_id: str, name: str | None = None) -> Command[Any]:
    return Command(
        update={
            "messages": [
                ToolMessage(content=message, tool_call_id=tool_call_id, status="error", name=name)
            ]
        }
    )


def invalid_request(tool_name: str, message: str, runtime: ToolRuntime) -> Command[Any]:
    """Error Command for a bad tool call (caught before any HTTP request)."""
    return _error(f"[{tool_name}] {message}", runtime.tool_call_id, tool_name)


def execute_request(
    *,
    tool_name: str,
    method: str,
    endpoint: str,
    runtime: ToolRuntime,
    payload: dict | None = None,
    params: dict | None = None,
) -> Command[Any]:
    """Resolve URL + auth from context, call the API, and shape the response.

    Small successes return inline; large ones offload to the VFS; errors surface
    the status and a truncated body.
    """
    context = getattr(runtime, "context", None)
    url = resolve_url(context, endpoint)
    if url is None:
        return _error(
            f"[{tool_name}] No API base URL configured. Set context.api_base_url or the "
            f"API_BASE_URL env var, or pass an absolute http(s):// endpoint. Got: {endpoint!r}",
            runtime.tool_call_id,
            tool_name,
        )

    try:
        status, body, _ = call_api(
            method, url, headers=auth_headers(context), payload=payload, params=params
        )
    except Exception as exc:  # noqa: BLE001 — surface network/transport errors to the agent
        return _error(f"[{tool_name}] {method} {endpoint} request failed: {exc}", runtime.tool_call_id, tool_name)

    body_text = _serialize(body)

    if status >= 400:
        return _error(
            f"[{tool_name}] {method} {endpoint} → HTTP {status}. {_truncate(body_text)}",
            runtime.tool_call_id,
            tool_name,
        )

    # Small response — return inline.
    if estimate_tokens(body_text) <= RESPONSE_OFFLOAD_TOKEN_LIMIT:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"{method} {endpoint} → HTTP {status}\n{body_text}",
                        tool_call_id=runtime.tool_call_id,
                        name=tool_name,
                    )
                ]
            }
        )

    # Large response — offload to the VFS, return a preview + path.
    path = f"{API_RESPONSES_PREFIX}/{sanitize_tool_call_id(runtime.tool_call_id)}.json"
    message = (
        f"{method} {endpoint} → HTTP {status}. Response too large; saved to {path} "
        f"(read it with read_file using offset/limit). Preview:\n\n{make_preview(body_text)}"
    )
    return Command(
        update={
            "files": {path: create_file_data(body_text)},
            "messages": [ToolMessage(content=message, tool_call_id=runtime.tool_call_id, name=tool_name)],
        }
    )
