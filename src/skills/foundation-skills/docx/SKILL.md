---
name: docx
description: Use when the user wants to read, create, or revise a Word document (.docx) — reports, letters, briefs, proposals, memos, formatted text deliverables. Triggers include "Word doc", "docx", "write up a report/letter/proposal", "summarize this into a document", "turn this into a Word file", or reading the contents of an existing .docx.
---

# DOCX Skill

## Purpose

Own Word-document work. There are two creation paths — pick deliberately:

- **Spec path (default for anything that should look designed)** — write a typed `DocumentSpec` to the artifact filesystem and `render_artifact` it. This is how you get themed colors, styled/banded tables, callouts, blockquotes, signature blocks — the polished output. Build it **plan-first, in passes**.
- **Quick path (`create_document`)** — one-shot markdown → plain `.docx`. Use only for throwaway/internal drafts where styling does not matter.

For reading an existing `.docx`, always use `parse_document` — the model cannot read the binary directly.

## When to use the spec path

Almost always, when the user wants a real deliverable: report, proposal, letter, brief, memo, one-pager. If you would be embarrassed to send flat black-on-white text, use the spec.

## Spec workflow (plan-first, build in passes)

1. **Clarify scope.** If audience, length, tone, or which sections to include are unclear and the choice changes the document, ask with `ask_question` (one batched set). Don't ask what you can reasonably infer.
2. **Read the example.** `read_file("/skills/foundation-skills/docx/references/document.example.json")` — it shows the envelope, theme, and every common block. Read `references/spec.md` for the full field catalog.
3. **Write the skeleton.** `write_file("/artifacts/new/artifact.json", <spec>)` with the title, theme, page setup, and the section headings as placeholders. This validates the spec, mints an artifact id, and makes it version 1. Note the id and version from the response.
4. **Fill in passes.** For each section, `edit_file("/artifacts/{id}/artifact.json", ..., current_version=N)` to replace a placeholder with real content. After each edit, `read_file` the spec back to confirm it landed and the version bumped. Expand any section that reads thin — short bullet stubs make a weak document.
5. **Render.** `render_artifact("/artifacts/{id}/artifact.json")` → it validates and writes the `.docx` to `/artifacts/{id}/exports/{file_name}`.
6. **Verify.** `parse_document` the export and confirm the headings/tables/text landed. Iterate on the spec and re-render if anything is off.
7. **Report** the export path + a short summary. The file is a binary deliverable — don't paste it inline.

## Block catalog (most-used)

`heading` (level 1–6), `paragraph`, `bullet_list` / `numbered_list` / `checklist` (items support nested `children`), `table`, `callout` (variant: info/success/warning/danger/neutral/accent), `blockquote`, `code_block`, `divider`, `page_break`, `image` (from a VFS `vfs_path` or `data_url`), `signature_block`, `toc`. `equation` and `chart` are accepted but render as a labeled placeholder in v1.

**Rich text:** any `text` field is either a plain string or a list of inline spans — `{"type":"text","text":"…","style":{…}}`, `{"type":"link","text":"…","href":"…"}`, `{"type":"code","text":"…"}`, `{"type":"break"}`. Use spans when you need a bold/colored run mid-sentence.

**Tables:** declare `columns` (each with a `key`), then `rows` as dicts keyed by those keys. Turn on `banded: true` for alternating row shading; set `header_style.background_color` to a theme token.

## Theming

Set `theme.color_palette` once (keys: primary, accent, neutral, text, bg, muted, success, warning, danger, info) and reference colors as `theme.primary` etc. anywhere a color is expected. Lengths are a number (points) or a string like `"12pt"`, `"1in"`, `"2cm"`. Unset fields inherit sensible defaults.

## Decision rules

- Polished deliverable → spec path. Internal scratch → `create_document` is fine.
- Build the skeleton first, then fill — don't try to emit the whole spec in one giant `write_file` for a long document.
- Express structure as blocks, never as prose describing structure.
- Pass `current_version` on every artifact `edit_file` so a stale edit is caught.

## Gotchas

- **Strict keys.** The spec rejects unknown fields (e.g. `font` instead of `font_family`, `fill` instead of `background_color`) — the error tells you the right name. Fix and re-write.
- `file_name` must end in `.docx`.
- `read_file` on a rendered `.docx` returns opaque binary — use `parse_document` to verify.
- A rendered doc lives in the VFS as base64; surfacing/downloading it to the user is the host app's job.
- Don't trust the "Rendered…" message as proof — parse the export back to confirm.
- `equation`/`chart` blocks render as placeholders today; don't promise live charts or typeset math.

## References Map

- `references/document.example.json` — a complete, renderable spec. Read it before writing your first spec.
- `references/spec.md` — full field catalog: envelope, theme, styles, every block, tables.
- `references/creating.md` — the quick `create_document` path (markdown→Word) for throwaway docs.
- `references/reading.md` — parsing an existing `.docx`: output modes, large-document handling.

## Completion criteria

- For reads: relevant content extracted and summarized (not dumped).
- For writes: the `.docx` export exists under `/artifacts/{id}/exports/`, and its content/structure was verified by parsing it back.
