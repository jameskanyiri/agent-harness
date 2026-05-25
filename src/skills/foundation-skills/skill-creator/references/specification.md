# Agent Skills — Specification

The complete format specification for a skill (from the Agent Skills spec).

## Directory structure

A skill is a directory containing, at minimum, a `SKILL.md` file:

```
skill-name/
├── SKILL.md          # Required: metadata + instructions
├── scripts/          # Optional: executable code
├── references/       # Optional: documentation
├── assets/           # Optional: templates, resources
└── ...               # Any additional files or directories
```

## SKILL.md format

`SKILL.md` must contain YAML frontmatter followed by Markdown content.

### Frontmatter fields

| Field | Required | Constraints |
|-------|----------|-------------|
| `name` | Yes | Max 64 chars. Lowercase letters, numbers, hyphens only. Must not start/end with a hyphen. Must match the parent directory name. |
| `description` | Yes | Max 1024 chars. Non-empty. Describes what the skill does and when to use it. |
| `license` | No | License name or reference to a bundled license file. |
| `compatibility` | No | Max 500 chars. Environment requirements (intended product, system packages, network access, etc.). |
| `metadata` | No | Arbitrary key→value string map for client-specific properties. |
| `allowed-tools` | No | Space-separated string of pre-approved tools. (Experimental; support varies.) |

Minimal example:

```markdown
---
name: skill-name
description: A description of what this skill does and when to use it.
---
```

With optional fields:

```markdown
---
name: pdf-processing
description: Extract PDF text, fill forms, merge files. Use when handling PDFs.
license: Apache-2.0
metadata:
  author: example-org
  version: "1.0"
---
```

### `name` rules
- 1–64 chars; unicode lowercase alphanumeric (`a-z`, `0-9`) and hyphens (`-`).
- No leading/trailing hyphen; no consecutive hyphens (`--`).
- Must match the parent directory name.

Valid: `pdf-processing`, `data-analysis`, `code-review`.
Invalid: `PDF-Processing` (uppercase), `-pdf` (leading hyphen), `pdf--processing` (double hyphen).

### `description` rules
- 1–1024 chars; describe **both** what the skill does and when to use it.
- Include specific keywords that help the agent identify relevant tasks.

Good: `Extracts text and tables from PDF files, fills PDF forms, and merges multiple PDFs. Use when working with PDF documents or when the user mentions PDFs, forms, or document extraction.`
Poor: `Helps with PDFs.`

### `compatibility`
Only include if the skill has specific environment needs (intended product, required packages, network access). Most skills don't need it. E.g. `Requires git, docker, jq, and access to the internet`.

### Body content
The Markdown after the frontmatter is the skill instructions — no format restrictions. Recommended: step-by-step instructions, input/output examples, common edge cases. The agent loads the **entire** body once the skill activates, so split long content into referenced files.

## Optional directories

- **`scripts/`** — executable code the agent can run. Self-contained or clearly document dependencies; include helpful error messages; handle edge cases.
- **`references/`** — additional docs the agent reads on demand. Keep each file focused (smaller files = less context used).
- **`assets/`** — static resources: templates, images, data files (lookup tables, schemas).

## Progressive disclosure

Agents load skills progressively, pulling in detail only as a task calls for it:

1. **Metadata** (~100 tokens): `name` + `description`, loaded at startup for all skills.
2. **Instructions** (< 5000 tokens recommended): the full `SKILL.md` body, loaded when the skill activates.
3. **Resources** (as needed): files in `scripts/`, `references/`, `assets/`, loaded only when required.

Keep `SKILL.md` under ~500 lines; move detailed reference material to separate files.

## File references

Reference other files with relative paths from the skill root, e.g. `references/REFERENCE.md` or `scripts/extract.py`. Keep references one level deep; avoid deeply nested reference chains.
