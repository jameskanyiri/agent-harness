from typing import Any

from langchain.agents.middleware.types import AgentMiddleware, ContextT, ModelRequest
from langchain_core.messages import SystemMessage

from src.middleware.ask_question_middleware.ask_question_tool import ask_question
from src.middleware.ask_question_middleware.prompt import ASK_QUESTION_SYSTEM_PROMPT


class AskQuestionMiddleware(AgentMiddleware[Any, ContextT]):
    """Give the agent an `ask_question` tool to pause and ask the user a choice.

    The tool uses LangGraph's `interrupt()` to halt the run, surface 1–3
    multiple-choice questions to the client, and resume with the user's answer
    (so the agent must run with a checkpointer for it to work).

    Run AFTER any middleware that *sets* the system message (DynamicPromptMiddleware),
    since it *appends* to the existing one.
    """

    def __init__(self) -> None:
        super().__init__()
        self.tools = [ask_question]

    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        extra = {"type": "text", "text": ASK_QUESTION_SYSTEM_PROMPT}
        if request.system_message is not None:
            new_content = [*request.system_message.content_blocks, extra]
        else:
            new_content = [extra]
        return request.override(system_message=SystemMessage(content=new_content))

    def wrap_model_call(self, request, handler):
        return handler(self._inject_system_prompt(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._inject_system_prompt(request))
