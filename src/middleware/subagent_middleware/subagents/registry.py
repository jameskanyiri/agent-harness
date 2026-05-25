"""Subagent definition + compilation machinery.

`SubagentConfig` describes a delegable subagent; `build_subagent` compiles one
into a runnable agent. The set of available subagents is assembled in
`subagents/__init__.py` (`DEFAULT_SUBAGENTS`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from langchain.agents import create_agent

from src.context.context import DEFAULT_MODEL, Context


@dataclass
class SubagentConfig:
    """Definition of a delegable subagent."""

    name: str
    """Identifier the main agent passes as `subagent_type` to the `task` tool."""

    description: str
    """What this subagent is for — shown in the task tool so the agent can choose."""

    system_prompt: str
    """The subagent's role/instructions (its base system prompt)."""

    middleware: list = field(default_factory=list)
    """Capability middleware that give the subagent its tools (filesystem, api, ...)."""

    tools: list = field(default_factory=list)
    """Extra plain tools, in addition to those contributed by middleware."""

    model: str = DEFAULT_MODEL
    """Initial model id; DynamicModelMiddleware overrides per run from context."""


def build_subagent(config: SubagentConfig):
    """Compile a `SubagentConfig` into a runnable agent."""
    return create_agent(
        model=config.model,
        tools=config.tools,
        system_prompt=config.system_prompt,
        context_schema=Context,
        middleware=config.middleware,
    )
