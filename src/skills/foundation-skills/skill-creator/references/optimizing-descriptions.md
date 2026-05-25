# Optimizing skill descriptions

A skill only helps if it gets activated. The `description` field is the primary mechanism the agent uses to decide whether to load a skill. Under-specified → it won't trigger when it should; over-broad → it triggers when it shouldn't.

## How triggering works

At startup the agent loads only each skill's `name` + `description` (progressive disclosure). When a task matches a description, it reads the full `SKILL.md`. So the description carries the entire triggering burden.

Nuance: agents typically consult skills only for tasks needing capability beyond what they can do alone. A trivial "read this PDF" may not trigger a PDF skill even with a perfect description. Specialized knowledge — an unfamiliar API, a domain workflow, an uncommon format — is where a good description matters.

## Writing effective descriptions

- **Imperative phrasing.** "Use this skill when…" rather than "This skill does…". The agent is deciding whether to act.
- **Focus on user intent, not implementation.** Describe what the user is trying to achieve; the agent matches against the request.
- **Be pushy.** Explicitly list contexts where it applies, including when the user doesn't name the domain ("even if they don't explicitly mention 'CSV' or 'analysis'").
- **Concise.** A few sentences to a short paragraph. Hard limit 1024 chars.

Before → after:

```yaml
# Before
description: Process CSV files.

# After
description: >
  Analyze CSV and tabular data files — compute summary statistics, add derived
  columns, generate charts, and clean messy data. Use this skill when the user
  has a CSV, TSV, or Excel file and wants to explore, transform, or visualize
  the data, even if they don't explicitly mention "CSV" or "analysis."
```

## Testing triggering (eval queries)

Build ~20 realistic prompts labeled `should_trigger` true/false (8–10 each).

**Should-trigger** queries vary in phrasing (formal/casual/typos), explicitness (name the domain vs not), detail (terse vs context-heavy), and complexity (single-step vs multi-step). The most useful are ones where the skill would help but the connection isn't obvious.

**Should-not-trigger** queries: the valuable ones are **near-misses** — share keywords/concepts but need something different (e.g. for a CSV-analysis skill, "update the formulas in my Excel budget" or "write a python script that uploads each CSV row to postgres"). Obvious irrelevant queries test nothing.

Add realism: file paths, personal context ("my manager asked…"), specific column/company names, casual language and typos.

Run each query through the agent with the skill installed; the skill "triggered" if the agent loaded its `SKILL.md`. A query passes if (should_trigger=true and triggered) or (should_trigger=false and not triggered).

**Run multiple times** (e.g. 3) since model behavior is nondeterministic; compute a **trigger rate**. A should-trigger query passes if rate > 0.5; a should-not-trigger passes if rate < 0.5.

## Avoid overfitting (train/validation split)

Split queries into a **train set (~60%)** to guide changes and a **validation set (~40%)** used only to check generalization. Keep a proportional mix of positives/negatives in each; fix the split across iterations.

## The optimization loop

1. Evaluate the description on train **and** validation sets.
2. Identify train-set failures (which should-trigger didn't, which should-not-trigger did).
3. Revise:
   - should-trigger failing → too narrow; broaden scope / add "when useful" context.
   - should-not-trigger false-firing → too broad; add what it does *not* do, clarify the boundary with adjacent skills.
   - Don't add specific keywords from failed queries (overfitting) — address the general category instead.
   - If stuck, try a structurally different framing, not incremental tweaks.
   - Keep under 1024 chars (descriptions grow during optimization).
4. Repeat until train passes or improvement plateaus (~5 iterations is usually enough).
5. Select the iteration with the best **validation** pass rate — it may not be the last one.

Finally: update the `description`, verify the char limit, and sanity-check with a few fresh prompts that were never part of optimization.
