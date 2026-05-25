from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import LS_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import list_dir
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


@tool(description=LS_TOOL_DESCRIPTION)
def ls(
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    path: str = "/",
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """List files and directories directly under `path`."""
    files = (runtime.state or {}).get("files") or {}
    entries = list_dir(files, path)
    content = "\n".join(entries) if entries else f"(no files under {path})"
    return Command(
        update={"messages": [ToolMessage(content=content, tool_call_id=runtime.tool_call_id)]}
    )
