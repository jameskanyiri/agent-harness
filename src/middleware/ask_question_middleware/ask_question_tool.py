from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command, interrupt

from src.middleware.ask_question_middleware.schema import Question
from src.middleware.ask_question_middleware.tool_description import ASK_QUESTION_TOOL_DESCRIPTION
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=ASK_QUESTION_TOOL_DESCRIPTION)
def ask_question(
    questions: list[Question],
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    runtime: ToolRuntime = None,
) -> Command[Any]:
    """Ask the user 1–3 multiple-choice questions and pause until they answer."""
    if not questions or len(questions) > 3:
        return _error("Provide 1 to 3 questions.", runtime.tool_call_id)
    for q in questions:
        if not 2 <= len(q.options) <= 4:
            return _error(
                f"Each question needs 2 to 4 options; '{q.question}' has {len(q.options)}.",
                runtime.tool_call_id,
            )

    # Pause the run and surface the questions to the client. The client renders
    # them, collects the user's answer, and resumes the graph with it as the
    # interrupt's return value. Requires a checkpointer on the agent.
    answer = interrupt(
        {"questions": [q.model_dump() for q in questions], "activity": activity}
    )

    content = answer if isinstance(answer, str) else str(answer)
    return Command(
        update={"messages": [ToolMessage(content=content, tool_call_id=runtime.tool_call_id)]}
    )
