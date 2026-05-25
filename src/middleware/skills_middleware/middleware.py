import os

from langchain.agents.middleware.types import AgentMiddleware, ContextT, ModelRequest
from langchain_core.messages import SystemMessage

from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.utils import register_disk_mount
from src.middleware.skills_middleware.prompt import (
    SKILLS_SYSTEM_PROMPT_TEMPLATE,
    format_skills_list,
)
from src.middleware.skills_middleware.registry import discover_skills

# src/middleware/skills_middleware/middleware.py -> up 3 levels = src/, then /skills.
DEFAULT_SKILLS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills"
)


class SkillsMiddleware(AgentMiddleware[FilesystemState, ContextT]):
    """Advertise a skills library and make its files readable via the VFS.

    - At construction: scans `skills_dir` recursively for `SKILL.md` files, builds
      the catalog (names + descriptions), and registers a read-only disk mount so
      `read_file` serves skill files straight from disk (no VFS copy).
    - `wrap_model_call`: appends the catalog + usage guidance to the system prompt.

    Requires `FilesystemMiddleware` (for `read_file`). Run AFTER `DynamicPromptMiddleware`
    (it appends to the system message).
    """

    state_schema = FilesystemState

    def __init__(self, skills_dir: str | None = None, *, vfs_prefix: str = "/skills") -> None:
        super().__init__()
        self._skills_dir = os.path.abspath(skills_dir or DEFAULT_SKILLS_DIR)
        self._vfs_prefix = vfs_prefix
        # Read the catalog once at build time — skill files don't change during a run.
        self._skills = discover_skills(self._skills_dir, vfs_prefix)
        # Serve skill files from disk on demand (read_file falls back to this mount).
        register_disk_mount(vfs_prefix, self._skills_dir)

    # ── Advertise the catalog in the system prompt ───────────────────────────
    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        if not self._skills:
            return request
        section = SKILLS_SYSTEM_PROMPT_TEMPLATE.format(
            skills_list=format_skills_list(self._skills)
        )
        extra = {"type": "text", "text": section}
        if request.system_message is not None:
            new_content = [*request.system_message.content_blocks, extra]
        else:
            new_content = [extra]
        return request.override(system_message=SystemMessage(content=new_content))

    def wrap_model_call(self, request, handler):
        return handler(self._inject_system_prompt(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._inject_system_prompt(request))
