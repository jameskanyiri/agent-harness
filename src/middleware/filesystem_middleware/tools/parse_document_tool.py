import base64
import os
from typing import Annotated, Any, Literal

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.config import (
    PARSE_RESULT_TOKEN_LIMIT,
    PARSED_DOCUMENTS_PREFIX,
)
from src.middleware.filesystem_middleware.document_utils.formats import infer_format
from src.middleware.filesystem_middleware.document_utils.parser import parse_document as _parse
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import PARSE_DOCUMENT_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import (
    create_file_data,
    estimate_tokens,
    make_preview,
)
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=PARSE_DOCUMENT_TOOL_DESCRIPTION)
def parse_document(
    file_path: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    format_hint: Literal["pdf", "docx", "xlsx", "pptx"] | None = None,
    output: Literal["markdown", "text", "json", "structure"] = "markdown",
    sheet: str | None = None,
    max_rows: int | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Extract content from a docx/xlsx/pptx/pdf file in the filesystem."""
    files = (runtime.state or {}).get("files") or {}
    fd = files.get(file_path)
    if fd is None:
        return _error(f"Error: File '{file_path}' not found", runtime.tool_call_id)

    fmt = infer_format(file_path=file_path, mime_type=fd.get("mime_type"), format_hint=format_hint)
    if fmt is None:
        return _error(
            f"Error: could not determine document format for '{file_path}'. Pass format_hint.",
            runtime.tool_call_id,
        )

    raw = fd["content"]
    data = base64.b64decode(raw) if fd.get("encoding") == "base64" else raw.encode("utf-8")

    try:
        parsed = _parse(data, fmt, output=output, sheet=sheet, max_rows=max_rows)
    except Exception as exc:  # noqa: BLE001 — surface parse failures to the agent
        return _error(f"Error parsing {fmt} '{file_path}': {exc}", runtime.tool_call_id)

    # Small enough: return inline.
    if estimate_tokens(parsed) <= PARSE_RESULT_TOKEN_LIMIT:
        return Command(
            update={"messages": [ToolMessage(content=parsed, tool_call_id=runtime.tool_call_id)]}
        )

    # Large: save to the VFS and return a preview + path.
    ext = "json" if output in ("json", "structure") else "md"
    name = os.path.splitext(os.path.basename(file_path))[0]
    out_path = f"{PARSED_DOCUMENTS_PREFIX}/{name}.{ext}"
    preview = make_preview(parsed)
    message = (
        f"Parsed '{file_path}' ({fmt}). Full output saved to {out_path} "
        f"(read it with read_file using offset/limit). Preview:\n\n{preview}"
    )
    return Command(
        update={
            "files": {out_path: create_file_data(parsed)},
            "messages": [ToolMessage(content=message, tool_call_id=runtime.tool_call_id)],
        }
    )
