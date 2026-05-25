# Evaluating skill output quality

Running structured evals tells you whether a skill works reliably — across varied prompts, in edge cases, and better than no skill at all — and gives a feedback loop for improving it.

## Designing test cases

A test case has: a **prompt** (realistic user message), an **expected output** (human-readable description of success), and optional **input files**. Store them in `evals/evals.json` in the skill directory:

```json
{
  "skill_name": "csv-analyzer",
  "evals": [
    {
      "id": 1,
      "prompt": "I have a CSV of monthly sales in data/sales_2025.csv. Find the top 3 months by revenue and make a bar chart.",
      "expected_output": "A bar chart showing the top 3 months by revenue, with labeled axes and values.",
      "files": ["evals/files/sales_2025.csv"]
    }
  ]
}
```

Tips: start with 2–3 cases; vary phrasing/detail/formality; cover at least one edge case; use realistic context (paths, column names). Don't define pass/fail checks yet.

## Running evals

Run each test case twice: **with the skill** and **without it** (or against the previous version) for a baseline. Give each run a clean context (a subagent or fresh session) so it follows only the `SKILL.md`.

Organize results per iteration:

```
csv-analyzer-workspace/iteration-1/
  eval-<name>/
    with_skill/    { outputs/, timing.json, grading.json }
    without_skill/ { outputs/, timing.json, grading.json }
  benchmark.json
```

For each run provide: the skill path (or none for baseline), the prompt, input files, and an output directory. Capture **timing** (`{"total_tokens": …, "duration_ms": …}`) so you can weigh quality gains against token/time cost.

## Writing assertions

Add assertions *after* seeing the first outputs — you often don't know what "good" looks like until then. Good assertions are programmatically verifiable, specific/observable, or countable ("The output file is valid JSON", "The chart has labeled axes", "≥3 recommendations"). Avoid vague ("output is good") or brittle ("uses exactly this phrase") ones. Reserve assertions for objective checks; leave style/feel to human review.

## Grading

Evaluate each assertion against the outputs → PASS/FAIL with concrete evidence (quote/reference the output). Use a script for mechanical checks (valid JSON, row count, file exists); an LLM for judgment calls. Record to `grading.json` with a summary `pass_rate`.

Principles: require concrete evidence for a PASS (a "Summary" heading with one vague sentence is a FAIL); and review the assertions themselves — fix ones that are too easy, too hard, or unverifiable. For comparing two versions, try **blind comparison** (judge both outputs without revealing which version).

## Aggregating + analyzing

Compute per-config stats (`pass_rate`, time, tokens) and a `delta` to `benchmark.json`. The delta shows what the skill costs vs buys (e.g. +13s but +50pp pass rate is likely worth it).

Patterns to look for:
- Assertions that **always pass in both** configs → remove (no signal).
- Assertions that **always fail in both** → broken assertion / too-hard test / wrong check; fix.
- Assertions that **pass with skill, fail without** → where the skill adds value; understand why.
- **High variance across runs** → flaky eval or ambiguous instructions; tighten with examples.
- **Time/token outliers** → read the transcript for the bottleneck.

## Human review

Assertions only check what you thought to write. A human catches technically-correct-but-misses-the-point outputs. Record actionable feedback per case (`feedback.json`); empty feedback = passed review.

## Iterating

Three signals drive improvement: **failed assertions** (specific gaps), **human feedback** (broader quality), **execution transcripts** (why things went wrong). Give all three + the current `SKILL.md` to an LLM and ask for changes, with guidance: generalize from feedback (don't patch specific examples), keep the skill lean (fewer better instructions; remove instructions that cause wasted work), explain the *why*, and bundle repeated helper logic into `scripts/`.

The loop: propose improvements → apply → rerun in a new `iteration-<N+1>/` → grade/aggregate → human review → repeat. Stop when satisfied, feedback is consistently empty, or improvement plateaus.
