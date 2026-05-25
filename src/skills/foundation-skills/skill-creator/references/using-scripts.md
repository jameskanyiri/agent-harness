# Using scripts in skills

Skills can instruct the agent to run shell commands and bundle reusable scripts in a `scripts/` directory.

## One-off commands

When an existing package already does the job, reference it directly in `SKILL.md` — no `scripts/` needed. Many ecosystems auto-resolve dependencies at runtime:

- **Python**: `uvx ruff@0.8.0 check .` (uv) or `pipx run 'ruff==0.8.0' check .`
- **Node**: `npx eslint@9 --fix .` (ships with npm) or `bunx eslint@9 --fix .`
- **Deno**: `deno run --allow-read npm:eslint@9 -- --fix .`
- **Go**: `go run golang.org/x/tools/cmd/goimports@v0.28.0 .`

Tips:
- **Pin versions** (`npx eslint@9.0.0`) for reproducibility.
- **State prerequisites** in `SKILL.md` (or the `compatibility` field) rather than assuming the environment has them.
- **Move complex commands into scripts.** A one-off command is fine for a few flags; once it's hard to get right, a tested script is more reliable.

## Referencing bundled scripts

Use relative paths from the skill root. List scripts in `SKILL.md` so the agent knows they exist, then instruct it to run them:

```markdown
## Available scripts
- `scripts/validate.sh` — validates configuration files
- `scripts/process.py` — processes input data

## Workflow
1. Run validation: `bash scripts/validate.sh "$INPUT_FILE"`
2. Process results: `python3 scripts/process.py --input results.json`
```

Script execution paths (in code blocks) are relative to the skill directory root, including when referenced from `references/*.md`.

## Self-contained scripts (inline dependencies)

Bundle a script that declares its own deps so the agent runs it with one command:

- **Python (PEP 723)** — declare deps in a `# /// script` block, run with `uv run scripts/extract.py`:
  ```python
  # /// script
  # dependencies = ["beautifulsoup4"]
  # ///
  from bs4 import BeautifulSoup
  ...
  ```
- **Deno** — `npm:`/`jsr:` import specifiers make scripts self-contained: `import * as cheerio from "npm:cheerio@1.0.0"`.
- **Bun** — auto-installs missing packages at runtime; pin in the import path.
- **Ruby** — `bundler/inline` with a `gemfile do … end` block.

## Designing scripts for agentic use

The agent reads stdout/stderr to decide what to do next.

- **No interactive prompts.** Agents run in non-interactive shells and will hang on TTY prompts. Accept input via flags, env vars, or stdin; on missing input, print a clear error with usage.
- **Document with `--help`** — a brief description, flags, and examples. This is how the agent learns the interface. Keep it concise.
- **Helpful error messages** — say what went wrong, what was expected, what to try (`Error: --format must be one of: json, csv, table. Received: "xml"`).
- **Structured output** — prefer JSON/CSV/TSV over free text so it's parseable by the agent and tools. Send data to stdout, diagnostics to stderr.
- **Idempotency** — agents may retry; "create if not exists" beats "fail on duplicate".
- **Input constraints** — reject ambiguous input with a clear error; use enums/closed sets.
- **Dry-run** — a `--dry-run` flag lets the agent preview destructive/stateful ops.
- **Meaningful exit codes** — distinct codes per failure type, documented in `--help`.
- **Safe defaults** — consider requiring `--confirm`/`--force` for destructive operations.
- **Predictable output size** — harnesses often truncate large tool output. Default to a summary/limit and support `--offset` (or require `--output <file>`/`-`) when output may be large.
