# Authoring skills — full reference

## Where skills live

Each skill is a directory containing at least a `SKILL.md`, placed under `src/skills/`. Skills are grouped into **category folders**: the universal ones live in `src/skills/foundation-skills/` (every product needs them); a product adds its own category folder (e.g. `src/skills/<product>/`) alongside.

`SkillsMiddleware` scans `src/skills/` recursively at startup — any directory containing a `SKILL.md` is a skill, regardless of nesting depth. It parses each `SKILL.md`'s frontmatter and advertises the catalog (names + descriptions + read paths) in the system prompt. The skill files themselves are served straight from disk by `read_file` (via a registered read-only mount), so they are not copied into state. The read path mirrors the layout (e.g. `/skills/foundation-skills/docx/SKILL.md`).

```
src/skills/
└── <category>/             # e.g. foundation-skills, or a product name
    └── <skill-name>/
        ├── SKILL.md        # required — frontmatter + body
        ├── references/     # optional — detail loaded on demand
        ├── templates/      # optional — output skeletons
        ├── examples/       # optional — worked examples
        └── scripts/        # optional — helper code
```

## Frontmatter spec

See `references/specification.md` for the full, canonical frontmatter spec (every field + rules). The essentials: a `---` YAML block at the top with required `name` (1–64 chars, lowercase/hyphens, **matches the directory name**) and `description` (≤1024 chars, what it does AND when to use it). **An empty `description` means the skill is skipped by discovery in this harness.** Minimal example:

```yaml
---
name: invoices
description: Use when the user wants to create, read, or reconcile invoices. Triggers: "draft an invoice", "mark invoice paid", "list overdue invoices".
---
```

## Writing the body

- **Purpose** — the unit of work and why it's worth a skill.
- **When to use / not use** — concrete trigger phrasings.
- **Workflow** — ordered steps; prescriptive where order matters.
- **Decision rules** — how to choose between options.
- **Gotchas** — the most valuable section: concrete, non-obvious corrections. Grow it whenever you correct a mistake.
- **References Map** — name each supporting file and *when* to read it (so they load on demand, not upfront).
- **Completion criteria** — how the agent knows it's truly done.

## Principles

- **Real expertise only.** Generic advice the model already knows adds noise. Capture specifics: exact fields, fragile ordering, silent failures.
- **Progressive disclosure.** SKILL.md is the entry point; push detail into `references/` and load it only when the workflow calls for it.
- **One skill, one job.** Don't bundle unrelated tasks.
- **Keep SKILL.md focused** (aim < ~500 lines); lean on references for depth.
