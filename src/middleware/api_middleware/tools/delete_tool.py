from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from src.middleware.api_middleware.shared import execute_request, invalid_request
from src.middleware.api_middleware.tool_description import DELETE_TOOL_DESCRIPTION
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION

_ABSOLUTE = ("/", "http://", "https://")


@tool(description=DELETE_TOOL_DESCRIPTION)
def delete(
    endpoint: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    payload: dict | None = None,
    params: dict | None = None,
    runtime: ToolRuntime[Any, FilesystemState] = None,
) -> Command[Any]:
    """Delete a resource via the product API (HTTP DELETE).

    Most deletes put the target id in the path or query, so `payload` is
    optional — but some APIs read the id (or a list of ids) from a DELETE
    request body, so a JSON body can be sent when the endpoint requires it.
    """
    if not endpoint.startswith(_ABSOLUTE):
        return invalid_request("delete", f"endpoint must start with '/'. Got: {endpoint!r}", runtime)
    return execute_request(
        tool_name="delete", method="DELETE", endpoint=endpoint, runtime=runtime, payload=payload, params=params
    )
