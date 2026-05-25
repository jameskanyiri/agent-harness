"""Discover skills on disk.

A skill is a directory containing a `SKILL.md` with YAML frontmatter (`name`,
`description`). Discovery builds the catalog advertised in the system prompt; the
skill files themselves are served from disk by `read_file` (via a registered disk
mount), so they are not copied into state.
"""

from __future__ import annotations

import logging
import os

import yaml

from src.middleware.skills_middleware.schema import SkillMetadata

logger = logging.getLogger(__name__)

SKILL_FILE = "SKILL.md"


def _parse_frontmatter(content: str) -> dict:
    """Extract the YAML frontmatter block (`---\\n…\\n---`) as a dict."""
    if not content.startswith("---"):
        return {}
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        data = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        logger.warning("Could not parse skill frontmatter")
        return {}
    return data if isinstance(data, dict) else {}


def discover_skills(skills_dir: str, vfs_prefix: str = "/skills") -> list[SkillMetadata]:
    """Find every `SKILL.md` under `skills_dir` (at any depth) and build the catalog.

    Skills may be grouped in category folders (e.g. `foundation-skill/docx/SKILL.md`);
    any directory that contains a `SKILL.md` is a skill, and the VFS path mirrors the
    on-disk layout.
    """
    skills: list[SkillMetadata] = []
    if not os.path.isdir(skills_dir):
        logger.warning("Skills dir not found: %s", skills_dir)
        return skills

    for root, _dirs, filenames in os.walk(skills_dir):
        if SKILL_FILE not in filenames:
            continue
        skill_md = os.path.join(root, SKILL_FILE)
        leaf = os.path.basename(root)
        try:
            with open(skill_md, encoding="utf-8") as f:
                front = _parse_frontmatter(f.read())
        except OSError:
            continue

        description = (front.get("description") or "").strip()
        if not description:
            logger.warning("Skill '%s' has no description in frontmatter — skipping", leaf)
            continue
        rel = os.path.relpath(skill_md, skills_dir).replace(os.sep, "/")
        skills.append(
            SkillMetadata(
                name=str(front.get("name") or leaf),
                description=description,
                path=f"{vfs_prefix}/{rel}",
            )
        )
    skills.sort(key=lambda s: s["name"])
    return skills
