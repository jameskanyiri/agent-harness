from langchain.agents.middleware.types import (
    AgentMiddleware,
    ContextT,
    ModelRequest,
)
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from typing_extensions import override

from src.middleware.todo_middleware.prompt import WRITE_TODOS_SYSTEM_PROMPT
from src.middleware.todo_middleware.state import PlanningState
from src.middleware.todo_middleware.write_todo_tool import write_todos


class TodoListMiddleware(AgentMiddleware[PlanningState, ContextT]):
    """Give the agent a `write_todos` tool to plan and track multi-step work.

    - Registers the `write_todos` tool and the `todos` state key.
    - Appends usage guidance to the system prompt on every model call.
    - Rejects parallel `write_todos` calls: the tool replaces the whole list,
      so two concurrent calls would make precedence ambiguous.

    Run this AFTER any middleware that *sets* the system message (e.g.
    DynamicPromptMiddleware), since it *appends* to the existing one.
    """

    state_schema = PlanningState

    def __init__(self) -> None:
        super().__init__()
        self.tools = [write_todos]

    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        # Append the todo guidance to whatever system message is already set,
        # preserving the base prompt set upstream.
        extra = {"type": "text", "text": WRITE_TODOS_SYSTEM_PROMPT}
        if request.system_message is not None:
            new_content = [*request.system_message.content_blocks, extra]
        else:
            new_content = [extra]
        return request.override(system_message=SystemMessage(content=new_content))

    def wrap_model_call(self, request, handler):
        # Sync path — `invoke()` / `stream()`.
        return handler(self._inject_system_prompt(request))

    async def awrap_model_call(self, request, handler):
        # Async path — `ainvoke()` / `astream()`.
        return await handler(self._inject_system_prompt(request))

    def _check_for_parallel_tool_calls(self, state: PlanningState) -> dict | None:
        messages = state["messages"]
        if not messages:
            return None

        last_ai_message = next(
            (m for m in reversed(messages) if isinstance(m, AIMessage)), None
        )
        if not last_ai_message or not last_ai_message.tool_calls:
            return None

        dupes = [
            tc for tc in last_ai_message.tool_calls if tc["name"] == "write_todos"
        ]
        if len(dupes) > 1:
            return {
                "messages": [
                    ToolMessage(
                        content="Error: `write_todos` must not be called in parallel.",
                        tool_call_id=tc["id"],
                        status="error",
                    )
                    for tc in dupes
                ]
            }
        return None

    @override
    def after_model(self, state, runtime):
        return self._check_for_parallel_tool_calls(state)

    @override
    async def aafter_model(self, state, runtime):
        return self._check_for_parallel_tool_calls(state)
