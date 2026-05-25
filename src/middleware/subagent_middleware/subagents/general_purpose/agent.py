"""The general-purpose subagent: same capabilities as the main agent."""

from src.middleware.api_middleware.middleware import ApiMiddleware
from src.middleware.dymanic_model.middleware import DynamicModelMiddleware
from src.middleware.filesystem_middleware.middleware import FilesystemMiddleware
from src.middleware.skills_middleware.middleware import SkillsMiddleware
from src.middleware.subagent_middleware.subagents.general_purpose.description import (
    GENERAL_PURPOSE_DESCRIPTION,
)
from src.middleware.subagent_middleware.subagents.general_purpose.prompt import (
    GENERAL_PURPOSE_PROMPT,
)
from src.middleware.subagent_middleware.subagents.registry import SubagentConfig
from src.middleware.think_middleware.middleware import ThinkMiddleware
from src.middleware.todo_middleware.middleware import TodoListMiddleware

GENERAL_PURPOSE = SubagentConfig(
    name="general-purpose",
    description=GENERAL_PURPOSE_DESCRIPTION,
    system_prompt=GENERAL_PURPOSE_PROMPT,
    middleware=[
        FilesystemMiddleware(),
        ApiMiddleware(),
        SkillsMiddleware(),
        TodoListMiddleware(),
        ThinkMiddleware(),
        DynamicModelMiddleware(),
    ],
)
