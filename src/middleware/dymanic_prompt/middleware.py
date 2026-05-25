from collections.abc import Awaitable, Callable

from langchain.agents.middleware.types import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.messages import SystemMessage

from .prompt import build_system_prompt


class DynamicPromptMiddleware(AgentMiddleware):
    """Set the base system prompt, rendered from the run's persona + context.

    This middleware owns the agent's base prompt: it builds the prompt fresh
    from `runtime.context` (persona fields, user, focus, ...) on every call, so
    one graph presents as a different product's assistant per run. Run it before
    middleware that *append* to the system message (filesystem, memory, todo).
    """

    def _apply_prompt(self, request: ModelRequest) -> ModelRequest:
        # Render the base prompt from the per-thread context, then set it as the
        # system message. `override` replaces (not appends), so this is the
        # foundation other middleware build on.
        system_prompt = build_system_prompt(request.runtime.context)
        return request.override(system_message=SystemMessage(content=system_prompt))

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        # Sync path — used when the agent runs via `invoke()` / `stream()`.
        return handler(self._apply_prompt(request))

    async def awrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], Awaitable[ModelResponse]],
    ) -> ModelResponse:
        # Async path — used when the agent runs via `ainvoke()` / `astream()`.
        return await handler(self._apply_prompt(request))
