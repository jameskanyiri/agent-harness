from typing import Annotated, NotRequired

from langchain.agents.middleware.types import AgentState, OmitFromInput

from src.middleware.todo_middleware.schema import Todo


class PlanningState(AgentState):
    """Agent state extended with a live todo list."""

    todos: Annotated[NotRequired[list[Todo]], OmitFromInput]
    """Todo items tracking task progress. Internal state — omitted from agent input."""
