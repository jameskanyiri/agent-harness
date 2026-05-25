from langchain.agents.middleware.types import AgentMiddleware, ModelRequest
from langchain_core.messages import SystemMessage

from src.middleware.think_middleware.prompt import THINK_SYSTEM_PROMPT
from src.middleware.think_middleware.think_tool import think


class ThinkMiddleware(AgentMiddleware):
    """Give the agent a `think` tool: a no-op reflection scratchpad.

    Registers the `think` tool and appends usage guidance to the system prompt.
    The tool has no side effects — its value is that the agent's reasoning lands
    in the message history, which improves reliability on complex, multi-step work.

    Stateless and free to call repeatedly (no parallel guard, unlike write_todos).
    Run AFTER any middleware that *sets* the system message (DynamicPromptMiddleware),
    since it *appends* to the existing one.
    """

    def __init__(self) -> None:
        super().__init__()
        self.tools = [think]

    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        # Append the think guidance to whatever system message is already set,
        # preserving the base prompt set upstream.
        extra = {"type": "text", "text": THINK_SYSTEM_PROMPT}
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
