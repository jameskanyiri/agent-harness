from collections.abc import Awaitable, Callable

from langchain.agents.middleware.types import AgentMiddleware, ModelRequest, ModelResponse
from langchain.chat_models import init_chat_model


class DynamicModelMiddleware(AgentMiddleware):
    """Swap in the model the caller selected on `runtime.context.model`.

    The harness wires a single graph; this middleware lets each run pick its
    model at request time instead of baking one in at build time.
    """

    def _apply_model(self, request: ModelRequest) -> ModelRequest:
        # Read the caller's choice off the per-thread runtime context. The
        # context validator guarantees it's one of SUPPORTED_MODELS (or the
        # default), so no need to re-validate here.
        selected_model = request.runtime.context.model

        # Build the chat model from its "provider:model" id (e.g.
        # "anthropic:claude-opus-4-7"); init_chat_model picks the right client.
        model = init_chat_model(selected_model)

        # Return a copy of the request with the model swapped in, leaving the
        # rest of the request (messages, tools, ...) untouched.
        return request.override(model=model)

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        # Sync path — used when the agent runs via `invoke()` / `stream()`.
        return handler(self._apply_model(request))

    async def awrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], Awaitable[ModelResponse]],
    ) -> ModelResponse:
        # Async path — used when the agent runs via `ainvoke()` / `astream()`.
        # Both methods must exist so the model swap applies regardless of how
        # the agent is invoked; they share `_apply_model` to avoid drift.
        return await handler(self._apply_model(request))
