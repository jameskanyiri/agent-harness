"""The `task` tool factory: closes over compiled subagent graphs.

The tool can't be a module-level function because it needs the compiled subagent
graphs built by the middleware. `build_task_tool` returns a StructuredTool with
both sync and async paths.
"""

from __future__ import annotations

from typing import Annotated, Any

from langchain.tools import ToolRuntime
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langgraph.types import Command

from src.middleware.shared import ACTIVITY_PARAM_DESCRIPTION
from src.middleware.subagent_middleware.tool_description import TASK_TOOL_DESCRIPTION


def _message_text(message: Any) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
        )
    return str(content)


def build_task_tool(subagent_graphs: dict[str, Any], available_agents: str) -> StructuredTool:
    description = TASK_TOOL_DESCRIPTION.format(available_agents=available_agents)

    def _unknown(subagent_type: str, tool_call_id: str) -> Command:
        allowed = ", ".join(f"`{k}`" for k in subagent_graphs)
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"Unknown subagent '{subagent_type}'. Available: {allowed}.",
                        tool_call_id=tool_call_id,
                        status="error",
                    )
                ]
            }
        )

    def _initial_state(runtime: ToolRuntime, description: str) -> dict:
        # Isolated context: the subagent gets only the brief, but shares the VFS.
        files = (runtime.state or {}).get("files") or {}
        return {"messages": [HumanMessage(content=description)], "files": dict(files)}

    def _result_command(result: dict, tool_call_id: str) -> Command:
        messages = result.get("messages") or []
        final = _message_text(messages[-1]).strip() if messages else ""
        update: dict[str, Any] = {
            "messages": [
                ToolMessage(
                    content=final or "(subagent returned no message)", tool_call_id=tool_call_id
                )
            ]
        }
        # Merge back any files the subagent wrote/changed.
        sub_files = result.get("files")
        if sub_files:
            update["files"] = sub_files
        return Command(update=update)

    def task(
        description: str,
        subagent_type: str,
        activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
        runtime: ToolRuntime,
    ) -> Command:
        """Delegate a self-contained task to a subagent (sync)."""
        if subagent_type not in subagent_graphs:
            return _unknown(subagent_type, runtime.tool_call_id)
        result = subagent_graphs[subagent_type].invoke(
            _initial_state(runtime, description), context=runtime.context
        )
        return _result_command(result, runtime.tool_call_id)

    async def atask(
        description: str,
        subagent_type: str,
        activity: Annotated[str, ACTIVITY_PARAM_DESCRIPTION],
        runtime: ToolRuntime,
    ) -> Command:
        """Delegate a self-contained task to a subagent (async)."""
        if subagent_type not in subagent_graphs:
            return _unknown(subagent_type, runtime.tool_call_id)
        result = await subagent_graphs[subagent_type].ainvoke(
            _initial_state(runtime, description), context=runtime.context
        )
        return _result_command(result, runtime.tool_call_id)

    return StructuredTool.from_function(
        func=task, coroutine=atask, name="task", description=description
    )
