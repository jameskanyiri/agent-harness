# Best practices for skill creators

How to write skills that are well-scoped and calibrated to the task.

## Start from real expertise

A common pitfall is asking an LLM to generate a skill from its general training knowledge — the result is vague ("handle errors appropriately") rather than the specific API patterns, edge cases, and conventions that make a skill valuable. Ground skills in real expertise.

**Extract from a hands-on task.** Do a real task with the agent, correcting it along the way, then extract the reusable pattern. Pay attention to: steps that worked, corrections you made, input/output formats, and project-specific context the agent didn't already know.

**Synthesize from existing artifacts.** Feed project-specific material into an LLM and ask it to synthesize a skill: internal docs/runbooks/style guides, API specs/schemas/configs, code-review comments and issue trackers, version-control history (patches/fixes), and real failure cases with their resolutions. Project-specific material beats generic references.

## Refine with real execution

The first draft usually needs work. Run the skill against real tasks and feed the results — all of them, not just failures — back in. Ask: what triggered false positives? what was missed? what could be cut? Even one execute-then-revise pass noticeably improves quality.

Read execution *traces*, not just outputs. Wasted steps usually mean: instructions too vague (agent tries several approaches), instructions that don't apply (agent follows them anyway), or too many options without a clear default.

## Spend context wisely

Once activated, the whole `SKILL.md` body competes for attention with everything else in the window.

- **Add what the agent lacks, omit what it knows.** Focus on project-specific conventions, domain procedures, non-obvious edge cases, and the particular tools/APIs to use. Don't explain what a PDF is or how HTTP works. For each line ask: "Would the agent get this wrong without this instruction?" If no, cut it.
- **Design coherent units.** Like a function: encapsulate one coherent unit of work that composes with other skills. Too narrow → many skills load for one task; too broad → hard to activate precisely.
- **Aim for moderate detail.** Concise, stepwise guidance with a working example beats exhaustive documentation. When covering every edge case, consider whether the agent's own judgment handles most.
- **Structure large skills with progressive disclosure.** Keep `SKILL.md` under ~500 lines / 5000 tokens. Move detail to `references/`, and tell the agent *when* to load each file ("Read `references/api-errors.md` if the API returns a non-200") rather than a generic "see references/".

## Calibrate control to fragility

- **Give freedom** when multiple approaches are valid — explain *why* rather than dictating exact steps (an agent that understands the purpose makes better context-dependent decisions).
- **Be prescriptive** when operations are fragile or a sequence must be exact ("Run exactly this command; do not add flags").
- Most skills mix both — calibrate each part independently.
- **Provide defaults, not menus.** Pick a default tool/approach and mention alternatives briefly, rather than listing equal options.
- **Favor procedures over declarations.** Teach *how to approach* a class of problems (reusable method), not *what to produce* for one instance.

## Patterns for effective instructions

Use the ones that fit; not every skill needs all.

- **Gotchas section** — the highest-value content: concrete, environment-specific corrections that defy reasonable assumptions (e.g. "the `users` table uses soft deletes — queries must include `WHERE deleted_at IS NULL`"). Keep gotchas in `SKILL.md` so the agent reads them before hitting the situation. When you correct an agent mistake, add it here.
- **Templates for output format** — provide a concrete template; agents pattern-match against structure better than prose. Long/conditional templates go in `assets/`.
- **Checklists for multi-step workflows** — an explicit `- [ ]` checklist helps the agent track progress and not skip steps.
- **Validation loops** — do the work, run a validator (script or checklist), fix issues, repeat until it passes.
- **Plan-validate-execute** — for batch/destructive ops: produce an intermediate plan in a structured format, validate it against a source of truth, then execute. The validation step (checking the plan against ground truth) is the key ingredient.
- **Bundle reusable scripts** — if the agent reinvents the same logic each run, write a tested script once in `scripts/`. See `using-scripts.md`.

See also: `evaluating-skills.md` (test output quality), `optimizing-descriptions.md` (trigger reliably).
