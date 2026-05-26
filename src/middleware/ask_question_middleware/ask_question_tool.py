import json
from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from langgraph.types import Command, interrupt

from src.middleware.ask_question_middleware.schema import Option
from src.middleware.ask_question_middleware.tool_description import ASK_QUESTION_TOOL_DESCRIPTION
from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION


def _error(message: str, tool_call_id: str) -> Command[Any]:
    return Command(
        update={"messages": [ToolMessage(content=message, tool_call_id=tool_call_id, status="error")]}
    )


@tool(description=ASK_QUESTION_TOOL_DESCRIPTION)
def ask_question(
    question: str,
    header: str,
    options: list[Option],
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
    multi_select: bool = False,
    runtime: ToolRuntime = None,
) -> Command[Any]:
    """Ask the user one multiple-choice question and pause until they answer."""
    if not 2 <= len(options) <= 4:
        return _error(f"Provide 2 to 4 options; got {len(options)}.", runtime.tool_call_id)

    # Pause the run and surface the question to the client in the exact shape its
    # AskQuestionCard recognizes — note the `kind: "ask_question"` discriminator.
    # The client renders it, collects the answer, and resumes the graph with the
    # interrupt's return value:
    #   {"answer": str}        — single-select
    #   {"answer": list[str]}  — multi-select
    #   {"dismissed": true, "reason": str}  — user closed it without answering
    # Requires a checkpointer on the agent.
    resume = interrupt(
        {
            "kind": "ask_question",
            "question": question,
            "header": header,
            "options": [o.model_dump() for o in options],
            "multi_select": multi_select,
        }
    )

    if isinstance(resume, dict) and resume.get("dismissed"):
        payload: dict[str, Any] = {
            "ok": False,
            "code": "no_answer",
            "error": resume.get("reason") or "The user dismissed the question without answering.",
        }
    else:
        answer = resume.get("answer") if isinstance(resume, dict) else resume
        payload = {"ok": True, "answer": answer}

    return Command(
        update={
            "messages": [
                ToolMessage(content=json.dumps(payload), tool_call_id=runtime.tool_call_id)
            ]
        }
    )
