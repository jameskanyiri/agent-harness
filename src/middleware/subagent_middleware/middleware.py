from langchain.agents.middleware.types import AgentMiddleware, ContextT, ModelRequest
from langchain_core.messages import SystemMessage

from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.subagent_middleware.prompt import TASK_SYSTEM_PROMPT
from src.middleware.subagent_middleware.subagents import (
    DEFAULT_SUBAGENTS,
    SubagentConfig,
    build_subagent,
)
from src.middleware.subagent_middleware.task_tool import build_task_tool


class SubagentMiddleware(AgentMiddleware[FilesystemState, ContextT]):
    """Let the main agent delegate isolated work to ephemeral subagents.

    Compiles the configured subagents once at construction and exposes them
    through a single `task` tool. Each delegation runs a subagent on its own
    brief (isolated message history) while sharing the `files` VFS, and returns
    the subagent's final message to the parent.

    Run AFTER any middleware that *sets* the system message (DynamicPromptMiddleware).
    """

    state_schema = FilesystemState

    def __init__(self, subagents: list[SubagentConfig] | None = None) -> None:
        super().__init__()
        configs = subagents if subagents is not None else DEFAULT_SUBAGENTS
        self._graphs = {c.name: build_subagent(c) for c in configs}
        available = "\n".join(f"- `{c.name}`: {c.description}" for c in configs)
        self.tools = [build_task_tool(self._graphs, available)]

    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        extra = {"type": "text", "text": TASK_SYSTEM_PROMPT}
        if request.system_message is not None:
            new_content = [*request.system_message.content_blocks, extra]
        else:
            new_content = [extra]
        return request.override(system_message=SystemMessage(content=new_content))

    def wrap_model_call(self, request, handler):
        return handler(self._inject_system_prompt(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._inject_system_prompt(request))
