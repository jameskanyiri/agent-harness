from typing import Annotated

from langchain.tools import tool

from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION
from src.middleware.think_middleware.tool_description import THINK_TOOL_DESCRIPTION


@tool(description=THINK_TOOL_DESCRIPTION)
def think(
    reflection: str,
    activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
) -> str:
    """Strategic reflection on progress and next steps.

    Takes no action and fetches nothing new — it records your reasoning so it lands
    in the message history. Use after a significant tool result, before deciding
    next steps, when assessing gaps, or before concluding. A good reflection covers
    findings, gaps, quality, and the decision to continue or proceed.

    Args:
        reflection: Your reasoning on progress, findings, gaps, and next steps.
    """
    # No side effects. Echo the reflection back so it's anchored as a tool result.
    return f"Reflection recorded: {reflection}"
