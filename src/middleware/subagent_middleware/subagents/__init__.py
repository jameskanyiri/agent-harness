"""Subagent definitions.

To add a subagent: create a `subagents/<name>/` package (with `agent.py` defining
a `SubagentConfig`, `prompt.py` for its text, and `__init__.py` exporting the
config), then import it and append it to `DEFAULT_SUBAGENTS` below. The
SubagentMiddleware exposes every entry through the `task` tool automatically.
"""

from src.middleware.subagent_middleware.subagents.general_purpose import GENERAL_PURPOSE
from src.middleware.subagent_middleware.subagents.registry import (
    SubagentConfig,
    build_subagent,
)

DEFAULT_SUBAGENTS: list[SubagentConfig] = [
    GENERAL_PURPOSE,
]

__all__ = ["DEFAULT_SUBAGENTS", "SubagentConfig", "build_subagent"]
