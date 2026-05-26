from langchain.agents.middleware.types import AgentMiddleware, ContextT, ModelRequest
from langchain_core.messages import SystemMessage

from src.middleware.api_middleware.prompt import API_SYSTEM_PROMPT
from src.middleware.api_middleware.tools.create_tool import create
from src.middleware.api_middleware.tools.delete_tool import delete
from src.middleware.api_middleware.tools.read_tool import read
from src.middleware.api_middleware.tools.update_tool import update
from src.middleware.filesystem_middleware.state import FilesystemState


class ApiMiddleware(AgentMiddleware[FilesystemState, ContextT]):
    """Create/read/update/delete tools that call the product's REST API.

    Auth (`access_token`/`cookie`) comes from the run's Context; the base URL comes
    from the `API_BASE_URL` env var. Large responses offload to the shared `files`
    VFS — read them back with `read_file` (so pair this with FilesystemMiddleware).

    Run AFTER any middleware that *sets* the system message (DynamicPromptMiddleware),
    since it *appends* to the existing one.
    """

    state_schema = FilesystemState

    def __init__(self) -> None:
        super().__init__()
        self.tools = [create, read, update, delete]

    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        extra = {"type": "text", "text": API_SYSTEM_PROMPT}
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
