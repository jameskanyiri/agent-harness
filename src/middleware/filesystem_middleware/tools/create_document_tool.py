import base64
from typing import Annotated, Any, Literal

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.document_utils.formats import mime_type_for_format
from src.middleware.filesystem_middleware.document_utils.generator import generate_document
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import CREATE_DOCUMENT_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import create_file_data, file_data_to_string
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=CREATE_DOCUMENT_TOOL_DESCRIPTION)
def create_document(
    file_path: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    format: Literal["docx", "xlsx", "pptx", "pdf"] = "docx",
    content: str | None = None,
    content_from: str | None = None,
    title: str | None = None,
    tables: list[dict[str, Any]] | None = None,
    sheets: list[dict[str, Any]] | None = None,
    slides: list[dict[str, Any]] | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Generate a docx/xlsx/pptx/pdf and save it into the filesystem."""
    if not file_path.startswith("/"):
        return _error(f"Error: Path must be absolute (start with /): '{file_path}'", runtime.tool_call_id)

    files = (runtime.state or {}).get("files") or {}

    # Resolve the markdown body from a VFS draft if requested.
    body = content
    if content_from:
        src = files.get(content_from)
        if src is None:
            return _error(f"Error: content_from file '{content_from}' not found", runtime.tool_call_id)
        body = file_data_to_string(src)

    try:
        data = generate_document(
            format, content=body, title=title, tables=tables, sheets=sheets, slides=slides
        )
    except Exception as exc:  # noqa: BLE001 — surface generation failures to the agent
        return _error(f"Error generating {format} '{file_path}': {exc}", runtime.tool_call_id)

    b64 = base64.b64encode(data).decode("ascii")
    fd = create_file_data(b64, encoding="base64", mime_type=mime_type_for_format(format))
    return Command(
        update={
            "files": {file_path: fd},
            "messages": [
                ToolMessage(
                    content=f"Created {format} document {file_path} ({len(data)} bytes).",
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )
