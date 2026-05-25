from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.artifacts.lifecycle import (
    apply_save,
    is_artifact_spec_path,
)
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import WRITE_FILE_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import READ_TAG, create_file_data
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


def _write_artifact(file_path: str, content: str, files: dict, tool_call_id: str) -> Command[Any]:
    """Validate + persist a spec written to an /artifacts/ path (mints id on the
    sentinel, snapshots a new version, enforces nothing here — the spec is the
    source of truth). Tags the resulting spec path as read so it can be edited next."""
    result = apply_save(files, file_path, content)
    if not result.ok:
        return _error(f"Error: {result.error}", tool_call_id)
    return Command(
        update={
            "files": result.files_update,
            "messages": [
                ToolMessage(
                    content=result.message,
                    tool_call_id=tool_call_id,
                    additional_kwargs={READ_TAG: f"/artifacts/{result.artifact_id}/artifact.json"},
                )
            ],
        }
    )


@tool(description=WRITE_FILE_TOOL_DESCRIPTION)
def write_file(
    file_path: str,
    content: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Create a new file with the given content."""
    if not file_path.startswith("/"):
        return _error(f"Error: Path must be absolute (start with /): '{file_path}'", runtime.tool_call_id)
    if not content or not content.strip():
        return _error("Error: content is required (empty/whitespace-only rejected).", runtime.tool_call_id)

    files = (runtime.state or {}).get("files") or {}

    # Artifact spec paths route through the validated lifecycle (mint id, version,
    # snapshot) instead of a plain write.
    if is_artifact_spec_path(file_path):
        return _write_artifact(file_path, content, files, runtime.tool_call_id)

    if file_path in files:
        return _error(
            f"Error: '{file_path}' already exists. Read it and use edit_file, or write to a new path.",
            runtime.tool_call_id,
        )

    return Command(
        update={
            "files": {file_path: create_file_data(content)},
            "messages": [
                ToolMessage(
                    content=f"Created file {file_path}",
                    tool_call_id=runtime.tool_call_id,
                    # Creating a file means its content is known — allow editing it
                    # without a separate read first.
                    additional_kwargs={READ_TAG: file_path},
                )
            ],
        }
    )
