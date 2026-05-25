import mimetypes
import os
from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.config import DEFAULT_READ_LIMIT, DEFAULT_READ_OFFSET
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import READ_FILE_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import (
    READ_TAG,
    build_media_content_block,
    disk_file_data,
    file_data_to_string,
    paginate,
)
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=READ_FILE_TOOL_DESCRIPTION)
def read_file(
    file_path: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    offset: int = DEFAULT_READ_OFFSET,
    limit: int = DEFAULT_READ_LIMIT,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Read a file: text is paginated with line numbers; binary is a media block."""
    files = (runtime.state or {}).get("files") or {}
    # VFS state first, then a read-only disk-backed mount (e.g. the skills library).
    fd = files.get(file_path) or disk_file_data(file_path)
    if fd is None:
        return _error(f"Error: File '{file_path}' not found", runtime.tool_call_id)

    # Tag the result so edit_file knows this path's content has been seen.
    read_tag = {READ_TAG: file_path}

    # Binary file -> return a multimodal content block the model can view.
    if fd.get("encoding", "utf-8") == "base64":
        mime = fd.get("mime_type") or mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        block = build_media_content_block(fd["content"], mime, os.path.basename(file_path))
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=[block], tool_call_id=runtime.tool_call_id, additional_kwargs=read_tag
                    )
                ]
            }
        )

    body = paginate(file_data_to_string(fd), offset, limit)
    return Command(
        update={
            "messages": [
                ToolMessage(content=body, tool_call_id=runtime.tool_call_id, additional_kwargs=read_tag)
            ]
        }
    )
