from src.middleware.skills_middleware.schema import SkillMetadata

SKILLS_SYSTEM_PROMPT_TEMPLATE = """## Skills System

You have access to a skills library that provides specialized capabilities and domain knowledge. Each skill is a `SKILL.md` file (plus optional `references/`, `templates/`, `examples/`, `scripts/`) that captures how to do a specific kind of work well.

**Available Skills:**

{skills_list}

**How to Use Skills (Progressive Disclosure):**

You see each skill's name and description above, but only read its full instructions when a task calls for it:

1. **Recognize when a skill applies** — check whether the user's task matches a skill's description.
2. **Read the skill's `SKILL.md`** — use `read_file` on the path shown above BEFORE doing substantial work. It carries the workflow, decision rules, and gotchas. (The default read limit covers a whole `SKILL.md`.)
3. **Follow its instructions** — and don't skip a matching skill.
4. **Let `SKILL.md` route you to supporting files** — it names `references/…`, `templates/…`, `examples/…` and *when* each becomes relevant. Read those with `read_file` on demand, not upfront. Once you've read a file this session, don't re-read it unless a step failed or you switched skills.

**When to Use Skills:**
- The user's request matches a skill's domain.
- You need specialized knowledge or a structured workflow for a complex task.
- A skill provides proven patterns and gotchas that keep you from known mistakes.

**Example Workflow:**

User: "Turn these notes into a Word doc."
1. Match the request to the `docx` skill in the list above.
2. `read_file` its `SKILL.md`.
3. Follow its workflow (draft markdown → `create_document` → verify by parsing back).
4. Read `references/creating.md` when `SKILL.md` points you there.

Remember: skills make you more capable and consistent. When in doubt, check whether a skill exists for the task."""


def format_skills_list(skills: list[SkillMetadata]) -> str:
    """Render the catalog as a bullet list with each skill's read path."""
    return "\n".join(
        f"- **`{s['name']}`**: {s['description']}\n  Read `{s['path']}` for full instructions."
        for s in skills
    )
