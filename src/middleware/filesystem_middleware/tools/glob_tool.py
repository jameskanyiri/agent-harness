from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import GLOB_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import glob_paths
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


@tool(description=GLOB_TOOL_DESCRIPTION)
def glob(
    pattern: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    path: str = "/",
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Find files whose path matches `pattern`."""
    files = (runtime.state or {}).get("files") or {}
    matches = glob_paths(files, pattern, path)
    content = "\n".join(matches) if matches else "No files found"
    return Command(
        update={"messages": [ToolMessage(content=content, tool_call_id=runtime.tool_call_id)]}
    )
