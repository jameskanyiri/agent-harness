---
name: skill-creator
description: Use when the user wants to create, author, write, or scaffold a new skill for this agent — i.e. package repeatable expertise (a workflow, domain rules, an API's quirks, a document style) into a SKILL.md so the agent reuses it. Triggers include "create a skill", "add a skill", "teach the agent how to…", "turn this into a skill", "write a SKILL.md".
---

# Skill Creator

## Purpose

Author a new skill: a folder under `src/skills/<name>/` containing a `SKILL.md` (and optional supporting files) that captures how to do a specific kind of work well. A good skill encodes *real, non-obvious* expertise — workflows, decision rules, and gotchas — not generic advice the model already knows.

## When to use

- The user asks to create/add a skill, or to "teach" the agent a repeatable task.
- You notice a workflow that recurs and would benefit from being written down once.

Do NOT use this to answer a one-off question — only to package reusable expertise.

## Workflow

1. **Gather the real expertise.** Ask the user (or extract from the conversation) the concrete steps, rules, and pitfalls. Skills built from generic knowledge are worthless — push for specifics: exact field names, the order operations must happen in, what silently fails.
2. **Choose a `name`.** 1–64 chars, lowercase `a-z`/`0-9`/hyphens, no leading/trailing/double hyphen. It MUST match the directory name.
3. **Write the `description`.** This is the trigger signal the agent sees in its prompt — make it keyword-rich and say *what it does AND when to use it* ("Use when the user wants to … Triggers: …"). Max ~1024 chars. This is the highest-leverage field; weak descriptions never fire.
4. **Draft `SKILL.md`** from `templates/skill_template.md` (read it). Keep the body focused; aim under ~500 lines. Put the most valuable, non-obvious corrections in a **Gotchas** section.
5. **Add supporting files only if needed** (progressive disclosure):
   - `references/*.md` — detail loaded on demand (API fields, long workflows, gotchas).
   - `templates/*` — output skeletons.
   - `examples/*` — worked end-to-end examples.
   - `scripts/*` — helper code.
   List them in a **References Map** in SKILL.md with *when* to read each.
6. **Create the files on disk** under a category folder, `src/skills/<category>/<name>/` — use `foundation-skills` for universal skills, or a product-specific category. SkillsMiddleware scans `src/skills/` recursively at startup, so a new skill becomes available on the next run/reload.
7. **Verify** the frontmatter parses (valid `---` block, `name` + `description` present) and the `name` matches the folder.

## Decision rules

- One skill = one coherent unit of work. Don't bundle unrelated tasks.
- Prescriptive steps where order is fragile; give latitude (with rationale) where several approaches are valid.
- Prefer linking to a `references/` file over inflating SKILL.md when detail is only sometimes needed.

## Gotchas

- An empty or missing `description` means the skill is **skipped** by discovery — it won't appear to the agent at all.
- The `name` in frontmatter must equal the folder name, or it's confusing to maintain.
- Don't dump the whole API into SKILL.md; advertise it and let the workflow pull `references/api.md` when a write is imminent.
- A skill is only as good as its **Gotchas** — capture the corrections you actually had to make, not textbook advice.

## References Map

- Use `templates/skill_template.md` as the starting skeleton for a new SKILL.md.
- Read `references/authoring.md` first — where skills live in THIS harness (category folders, recursive discovery, disk reads) and a section-by-section guide.
- Read `references/specification.md` for the canonical SKILL.md format: every frontmatter field, directory structure, progressive disclosure, file references.
- Read `references/best-practices.md` before writing the body — scoping, what to include/omit, calibrating prescriptiveness, and instruction patterns (gotchas, templates, checklists, validation loops).
- Read `references/optimizing-descriptions.md` when the `description` needs to trigger reliably — how to write and test it with eval queries and train/validation splits.
- Read `references/using-scripts.md` when the skill bundles or runs scripts — one-off commands, self-contained scripts, and designing script interfaces for agentic use.
- Read `references/evaluating-skills.md` to test output quality with eval-driven iteration (test cases, assertions, grading, benchmarks).

## Completion criteria

- `src/skills/<name>/SKILL.md` exists with valid frontmatter (`name` matches folder, non-empty `description`).
- The body has a clear workflow and a concrete Gotchas section.
- Supporting files (if any) are listed in the References Map with load triggers.
