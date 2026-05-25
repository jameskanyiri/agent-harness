from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from src.middleware.api_middleware.shared import execute_request, invalid_request
from src.middleware.api_middleware.tool_description import READ_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION

_ABSOLUTE = ("/", "http://", "https://")


@tool(description=READ_TOOL_DESCRIPTION)
def read(
    endpoint: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    params: dict | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Read or list resources via the product API (HTTP GET)."""
    if not endpoint.startswith(_ABSOLUTE):
        return invalid_request("read", f"endpoint must start with '/'. Got: {endpoint!r}", runtime)
    return execute_request(
        tool_name="read", method="GET", endpoint=endpoint, runtime=runtime, params=params
    )
