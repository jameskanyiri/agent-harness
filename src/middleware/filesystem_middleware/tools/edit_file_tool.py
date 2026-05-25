from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.artifacts.lifecycle import (
    artifact_id_from_spec_path,
    check_stale,
    revalidate,
    snapshot_after_edit,
)
from src.middleware.filesystem_middleware.artifacts.lifecycle import (
    current_version as live_version,
)
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import EDIT_FILE_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import (
    file_data_to_string,
    path_was_read,
    perform_string_replacement,
    update_file_data,
)
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=EDIT_FILE_TOOL_DESCRIPTION)
def edit_file(
    file_path: str,
    old_string: str,
    new_string: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    replace_all: bool = False,
    current_version: int | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Replace an exact string in an existing file.

    For artifact specs (`/artifacts/{id}/artifact.json`), pass `current_version` (the
    version you last read) so a concurrent change is caught; the edited spec is
    re-validated and snapshotted as a new version."""
    state = runtime.state or {}
    files = state.get("files") or {}
    fd = files.get(file_path)
    if fd is None:
        return _error(f"Error: File '{file_path}' not found", runtime.tool_call_id)

    # Enforce read-before-edit: the file must have been read (or written) earlier
    # so old_string reflects its real current content.
    if not path_was_read(state.get("messages") or [], file_path):
        return _error(
            f"Error: You must read '{file_path}' with read_file before editing it.",
            runtime.tool_call_id,
        )

    artifact_id = artifact_id_from_spec_path(file_path)
    if artifact_id is not None:
        stale = check_stale(files, artifact_id, current_version)
        if stale:
            return _error(f"Error: {stale}", runtime.tool_call_id)

    result = perform_string_replacement(file_data_to_string(fd), old_string, new_string, replace_all)
    if isinstance(result, str):  # error message
        return _error(result, runtime.tool_call_id)

    new_content, occurrences = result

    # Artifact specs: re-validate the edited spec and snapshot a new version.
    if artifact_id is not None:
        invalid = revalidate(new_content)
        if invalid:
            return _error(f"Error: {invalid}", runtime.tool_call_id)
        files_update = snapshot_after_edit(files, artifact_id, new_content)
        new_version = live_version(files, artifact_id) + 1
        return Command(
            update={
                "files": files_update,
                "messages": [
                    ToolMessage(
                        content=(
                            f"Edited {file_path} ({occurrences} replacement(s)); "
                            f"artifact {artifact_id} is now version {new_version}."
                        ),
                        tool_call_id=runtime.tool_call_id,
                    )
                ],
            }
        )

    return Command(
        update={
            "files": {file_path: update_file_data(fd, new_content)},
            "messages": [
                ToolMessage(
                    content=f"Edited {file_path} ({occurrences} replacement(s))",
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )
