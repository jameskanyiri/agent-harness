from typing import Annotated, Any, Literal

from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from src.middleware.api_middleware.shared import execute_request, invalid_request
from src.middleware.api_middleware.tool_description import UPDATE_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION

_ABSOLUTE = ("/", "http://", "https://")


@tool(description=UPDATE_TOOL_DESCRIPTION)
def update(
    endpoint: str,
    payload: dict,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    method: Literal["PATCH", "PUT"] = "PATCH",
    params: dict | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Update a resource via the product API (HTTP PATCH or PUT)."""
    if not endpoint.startswith(_ABSOLUTE):
        return invalid_request("update", f"endpoint must start with '/'. Got: {endpoint!r}", runtime)
    if not payload:
        return invalid_request("update", "payload must be a non-empty JSON object.", runtime)
    return execute_request(
        tool_name="update", method=method, endpoint=endpoint, runtime=runtime, payload=payload, params=params
    )
