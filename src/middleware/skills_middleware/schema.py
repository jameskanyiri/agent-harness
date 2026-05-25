from typing import TypedDict


class SkillMetadata(TypedDict):
    """Parsed catalog entry for one skill (from its SKILL.md frontmatter)."""

    name: str
    """Skill identifier (matches the skill's directory name)."""

    description: str
    """What the skill does and when to use it — the trigger signal for the model."""

    path: str
    """VFS path to the skill's SKILL.md (e.g. '/skills/docx/SKILL.md')."""
