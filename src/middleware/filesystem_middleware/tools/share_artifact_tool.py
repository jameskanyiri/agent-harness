"""`share_artifact` — render an artifact spec and upload it, returning a
download URL the user can actually open.

`render_artifact` only writes the rendered file into the per-conversation virtual
filesystem, which the user can't reach. This tool renders the same spec, POSTs the
bytes to the product's chat-attachments upload endpoint (authenticated with the
forwarded session cookie), and returns the signed `download_url` for the agent to
share in chat. Mirrors the splotch-agent `share_artifact` tool.
"""

import json
from typing import Annotated, Any

import httpx
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.api_middleware.http import base_url
from src.middleware.filesystem_middleware.artifacts.lifecycle import artifact_id_from_spec_path
from src.middleware.filesystem_middleware.artifacts.renderers import render_artifact as _render
from src.middleware.filesystem_middleware.artifacts.validation import parse_and_validate
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import SHARE_ARTIFACT_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import file_data_to_string
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION

# Where the product accepts a multipart file upload and returns a signed URL.
UPLOAD_PATH = "/api/chat-attachments/upload"
# Informational only — the product sets the real TTL on the signed URL.
SIGNED_URL_TTL_SECONDS = 60 * 60 * 24 * 7


def _err(tool_call_id: str, code: str, error: str, **extra: Any) -> Command[Any]:
    payload = {"ok": False, "code": code, "error": error, **extra}
    return Command(
        update={
            "messages": [
                ToolMessage(content=json.dumps(payload), tool_call_id=tool_call_id, status="error")
            ]
        }
    )


def _ensure_ext(file_name: str | None, ext: str) -> str:
    name = (file_name or "document").strip() or "document"
    return name if name.lower().endswith(f".{ext}") else f"{name}.{ext}"


@tool(description=SHARE_ARTIFACT_TOOL_DESCRIPTION)
def share_artifact(
    file_path: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Render an artifact spec, upload it, and return a shareable download URL."""
    tool_call_id = runtime.tool_call_id

    artifact_id = artifact_id_from_spec_path(file_path)
    if artifact_id is None:
        return _err(
            tool_call_id,
            "invalid_input",
            f"'{file_path}' is not an artifact spec path (expected /artifacts/{{id}}/artifact.json).",
            path=file_path,
        )

    files = (runtime.state or {}).get("files") or {}
    fd = files.get(file_path)
    if fd is None:
        return _err(
            tool_call_id,
            "not_found",
            f"No artifact spec at '{file_path}'. Write it with write_file first.",
            path=file_path,
        )

    result = parse_and_validate(file_data_to_string(fd))
    if not result.ok:
        return _err(
            tool_call_id,
            "invalid_spec",
            "Artifact spec is invalid; fix it and retry:\n" + result.render_errors(),
            path=file_path,
        )

    spec = result.spec
    try:
        data, mime, ext = _render(spec, files)
    except Exception as exc:  # noqa: BLE001 — surface render failures to the agent
        return _err(tool_call_id, "render_failed", f"Renderer failed: {exc}", path=file_path)

    base = base_url()
    if not base:
        return _err(
            tool_call_id,
            "upstream_error",
            "No API base URL configured. Set the API_BASE_URL env var.",
            path=file_path,
        )

    context = getattr(runtime, "context", None)
    cookie = getattr(context, "cookie", None)
    headers = {"Cookie": cookie} if cookie else {}
    file_name = _ensure_ext(spec.file_name, ext)

    try:
        with httpx.Client(timeout=60) as client:
            resp = client.post(
                f"{base}{UPLOAD_PATH}",
                headers=headers,
                files={"file": (file_name, data, mime)},
            )
    except Exception as exc:  # noqa: BLE001 — surface network errors to the agent
        return _err(
            tool_call_id,
            "network_error",
            f"Network error uploading the artifact: {exc}",
            path=file_path,
            file_name=file_name,
        )

    if resp.status_code >= 400:
        try:
            message = resp.json().get("error") or f"HTTP {resp.status_code}"
        except Exception:  # noqa: BLE001
            message = f"HTTP {resp.status_code}"
        code = (
            "permission_denied"
            if resp.status_code in (401, 403)
            else "file_too_large"
            if resp.status_code == 413
            else "upstream_error"
        )
        return _err(tool_call_id, code, message, path=file_path, file_name=file_name, status=resp.status_code)

    try:
        body = resp.json()
    except Exception:  # noqa: BLE001
        return _err(tool_call_id, "upstream_error", "Upload response was not JSON.", path=file_path)

    uploaded = (body.get("files") or [None])[0]
    if not uploaded or not uploaded.get("signedUrl"):
        return _err(
            tool_call_id,
            "upstream_error",
            "Upload succeeded but the response had no signed URL.",
            path=file_path,
            file_name=file_name,
        )

    payload = {
        "ok": True,
        "action": "share",
        "file_name": uploaded.get("name") or file_name,
        "mime_type": uploaded.get("mimeType") or mime,
        "download_url": uploaded.get("signedUrl"),
        "storage_path": uploaded.get("storagePath"),
        "size_bytes": uploaded.get("size") or len(data),
        "expires_in_seconds": SIGNED_URL_TTL_SECONDS,
        "spec_path": file_path,
    }
    return Command(
        update={"messages": [ToolMessage(content=json.dumps(payload), tool_call_id=tool_call_id)]}
    )
