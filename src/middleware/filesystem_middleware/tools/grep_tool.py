from typing import Annotated, Any, Literal

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tool_description import GREP_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.utils import grep_files
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


@tool(description=GREP_TOOL_DESCRIPTION)
def grep(
    pattern: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    path: str | None = None,
    glob: str | None = None,
    output_mode: Literal["files_with_matches", "content", "count"] = "files_with_matches",
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Literal text search across files in the virtual filesystem."""
    files = (runtime.state or {}).get("files") or {}
    content = grep_files(files, pattern, path, glob, output_mode)
    return Command(
        update={"messages": [ToolMessage(content=content, tool_call_id=runtime.tool_call_id)]}
    )
