import base64
from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.artifacts.lifecycle import (
    artifact_id_from_spec_path,
    export_path,
)
from src.middleware.filesystem_middleware.artifacts.renderers import render_artifact as _render
from src.middleware.filesystem_middleware.artifacts.validation import parse_and_validate
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import RENDER_ARTIFACT_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import create_file_data, file_data_to_string
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION

_MIME = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=RENDER_ARTIFACT_TOOL_DESCRIPTION)
def render_artifact(
    file_path: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Validate an artifact spec and render it to a .docx/.xlsx export."""
    artifact_id = artifact_id_from_spec_path(file_path)
    if artifact_id is None:
        return _error(
            f"Error: '{file_path}' is not an artifact spec path "
            "(expected /artifacts/{id}/artifact.json).",
            runtime.tool_call_id,
        )

    files = (runtime.state or {}).get("files") or {}
    fd = files.get(file_path)
    if fd is None:
        return _error(f"Error: Artifact spec '{file_path}' not found.", runtime.tool_call_id)

    result = parse_and_validate(file_data_to_string(fd))
    if not result.ok:
        return _error(
            "Artifact spec is invalid — fix these and re-render:\n" + result.render_errors(),
            runtime.tool_call_id,
        )

    spec = result.spec
    try:
        data, _mime, ext = _render(spec, files)
    except Exception as exc:  # noqa: BLE001 — surface render failures to the agent
        return _error(f"Error rendering artifact {artifact_id}: {exc}", runtime.tool_call_id)

    out_path = export_path(artifact_id, spec.file_name)
    b64 = base64.b64encode(data).decode("ascii")
    fd_out = create_file_data(b64, encoding="base64", mime_type=_MIME.get(ext))

    warn = ("\nWarnings:\n" + "\n".join(f"- {w}" for w in result.warnings)) if result.warnings else ""
    return Command(
        update={
            "files": {out_path: fd_out},
            "messages": [
                ToolMessage(
                    content=(
                        f"Rendered {spec.artifact_type} '{spec.title}' to {out_path} "
                        f"({len(data)} bytes)." + warn
                    ),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )
