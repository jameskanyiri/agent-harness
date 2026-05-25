from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from src.middleware.api_middleware.shared import execute_request, invalid_request
from src.middleware.api_middleware.tool_description import CREATE_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION

_ABSOLUTE = ("/", "http://", "https://")


@tool(description=CREATE_TOOL_DESCRIPTION)
def create(
    endpoint: str,
    payload: dict,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    params: dict | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Create a resource via the product API (HTTP POST)."""
    if not endpoint.startswith(_ABSOLUTE):
        return invalid_request("create", f"endpoint must start with '/'. Got: {endpoint!r}", runtime)
    if not payload:
        return invalid_request("create", "payload must be a non-empty JSON object.", runtime)
    return execute_request(
        tool_name="create", method="POST", endpoint=endpoint, runtime=runtime, payload=payload, params=params
    )
