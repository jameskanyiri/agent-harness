from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION
from src.middleware.todo_middleware.schema import Todo
from src.middleware.todo_middleware.tool_description import WRITE_TODOS_TOOL_DESCRIPTION


@tool(description=WRITE_TODOS_TOOL_DESCRIPTION)
def write_todos(
    todos: list[Todo],
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    runtime: ToolRuntime = None,
) -> Command[Any]:
    """Create and manage a structured task list for the current work session."""
    # The tool replaces the entire list; the agent always sends the full set.
    return Command(
        update={
            "todos": todos,
            "messages": [
                ToolMessage(
                    content=f"Updated todo list to {todos}",
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )
