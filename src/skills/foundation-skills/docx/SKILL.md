---
name: docx
description: Use when the user wants to read, create, revise, or FILL a Word document (.docx) — reports, letters, briefs, proposals, memos, forms, formatted text deliverables — OR whenever a .docx is uploaded or supplied as a template to mirror, fill in, or match. Triggers include "Word doc", "docx", "write up a report/letter/proposal", "summarize this into a document", "turn this into a Word file", "fill this in", "complete this form/template", "use this template", "follow this format/document", "match this document", "rebuild this", or reading the contents of an existing .docx. Whenever a .docx is provided and the user wants to fill or mirror it, read this skill's "Mirroring or filling a provided template" section.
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

## Mirroring or filling a provided template

When a template `.docx` is supplied — or the user says "use this template", "follow this format", "match this document", "fill this in", or "complete this form" — **the template is the authority for layout. Do not invent your own structure.** Mirror it. This is the most common way to get the template wrong, so be deliberate.

**1. Extract the skeleton AND the styling.** Read the template twice:
- `parse_document(template_path, output="json")` → `{paragraphs: [{type, level, text}], tables: [{headers, rows}]}`: every heading (with its level), every paragraph, and every table, in document order. If it was saved to `/parsed_documents/…`, page through the whole thing with `read_file` — don't work from a partial read.
- `parse_document(template_path, output="structure")` → the visual design as JSON: `theme` (color slots), `defaults` (base font + size), `headings` (Heading1..9 fonts/colors/sizes), `namedStyles` (Title/Subtitle/…), `page` (size + margins in inches), and table fill colors. This is what lets you match the branding, not just the words.

**2. Reproduce the skeleton exactly in the spec.**
- Same sections, in the **same order**, at the **same heading levels**. Never add, drop, rename, merge, split, or reorder sections the template has.
- Same tables, with the **same columns and header labels**, in the same place. Keep the rows that are meant to be filled.
- Copy every piece of static/boilerplate text **verbatim** — section titles, labels, legal lines, fixed sentences, instructions. Do not paraphrase or "improve" the template's wording.

**3. Match the styling from `output="structure"` — required, not optional.** A template job MUST call `parse_document(output="structure")` and drive the spec's `theme`/`page` from it. Never leave the default theme in place when a template was provided.
- `theme.color_palette` (values are 6-digit hex, no `#`): set `primary` ← the `Heading1`/`Title` style `color` if it has one, else `accent1`; `accent` ← `accent2` (else `accent1`); `text` ← `dark1`; `bg` ← `light1`; `neutral`/`muted` ← `dark2` (or a mid grey). Set every key you have a source for — don't set some and leave the rest at default.
- Fonts: `theme.font_family` ← `defaults.font`; `theme.font_family_heading` ← the `Heading1` style's font (fall back to `defaults.font`); `theme.font_size_base` ← `defaults.sizePt`. A `theme:<name>` value (e.g. `theme:minorHAnsi`) means the template used its theme font — pick a clean matching sans body font, don't write the literal token.
- `page`: set the size and `margins` (top/right/bottom/left, inches) from `page`.
- **Make the colors actually appear — setting the palette is not enough.** A palette no block references just renders as plain black text. Reference the tokens where color shows: headings carry `theme.primary` (or the extracted `Heading` color); tables set `header_style.background_color` to a `tables.shadings` fill (or `theme.primary`) with `banded: true`; callouts/dividers/accents use `theme.accent`.
- **Self-check the colors before you render** (this is the only color check you get): `parse_document` cannot read colors back out of a rendered `.docx`, so you can NOT verify them by re-parsing the export. Instead confirm by construction — each `color_palette` hex equals the value you extracted from the template, and the heading/table blocks reference those tokens. If you skipped `output="structure"` or left default colors, the document is wrong — go back and fix it.

**4. Fill — the default when a template is given.** Treat the template as a form. Identify its variable fields: placeholders like `{{company}}`, `[DATE]`, `__________`, `<value>`, `XXXX`, "TBD"; "Label:" lines with a blank/stub value; and empty cells under a table header. Replace **only those** with values explicitly supplied in the job inputs / splotches. Leave everything else exactly as written.
- **Never invent** a missing value — no fabricated invoice numbers, dates, rates, totals, names, or addresses. If a required field has no supplied value, leave it as a clearly-marked blank (e.g. keep the placeholder) and ask **one** batched `ask_question` listing every missing field. Filling a form with plausible-looking fake data is the worst failure mode here.
- Put the splotch content into the section it belongs to. If a template section has no matching input, keep its boilerplate and blank the variable parts rather than padding it with invented prose.

**5. What still won't carry over.** `output="structure"` gives you the palette, fonts, page geometry, and table fills — but **not** embedded images/logos or headers/footers (`parse_document` can't extract those). Reproduce structure, text, and styling faithfully; if the template had a logo or a running header/footer, say so plainly rather than pretending it was reproduced.

**6. Verify against the template.** After `render_artifact`, `parse_document` the export and check it section-by-section against the template's skeleton: every section present and in order, every table present with its columns, static text intact, and every variable field either filled from supplied data or left as a marked blank. If anything is missing, reordered, or paraphrased, fix the spec and re-render — don't ship a doc that drifts from the template. (This re-parse covers structure, text, and fills only — **not** colors or fonts, which you already locked in by construction in step 3; the re-parse will never catch a wrong color, so step 3's self-check is what guards styling.)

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
