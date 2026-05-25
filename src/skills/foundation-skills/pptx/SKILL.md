---
name: pptx
description: Use when the user wants to read or create a PowerPoint presentation (.pptx) — slide decks, pitches, summaries-as-slides, readouts. Triggers include "PowerPoint", "pptx", "slides", "slide deck", "presentation", "turn this into slides", "make a deck", or reading the contents of an existing .pptx.
---

# PPTX Skill

## Purpose

Own PowerPoint work via the filesystem document tools: extract text from an existing `.pptx`, or generate a new deck. The model cannot read a `.pptx` binary directly — always use `parse_document` / `create_document`.

## When to use

- The user references a `.pptx` and wants its content read/summarized → `parse_document`. See `references/reading.md`.
- The user wants a deck produced → `create_document(format="pptx", ...)`. See `references/creating.md`.

Not for documents (use `docx`) or spreadsheets (`xlsx`).

## Workflow

1. **Reading** — `parse_document(file_path, output="markdown")` returns the text per slide. Large decks offload to the VFS; `read_file` in chunks.
2. **Creating** — pass structured `slides`: `create_document(format="pptx", slides=[{"title": "Q3 Results", "bullets": ["Revenue +12%", "Churn -3%"]}, {"title": "Next Steps", "bullets": ["Hire 2 AEs"]}])`. Each dict is one slide.
3. **Revising** — no in-place edit tool. To change a deck: `parse_document` it, rebuild the slides, then `create_document` a new file.
4. **Verify** — `parse_document` the deck you created and confirm the slides before reporting done.
5. **Report** the saved path and a brief outline of the deck.

## Decision rules

- Prefer the structured `slides` argument over a single `content` blob — it yields one slide per item with a proper title and body. (If you omit `slides`, a single slide is built from `title` + `content`.)
- One idea per bullet; keep bullets short and parallel. Aim for a handful of bullets per slide, not a wall of text.
- Order slides as a narrative: title/summary → details → next steps.

## Gotchas

- `read_file` on a `.pptx` returns binary — always use `parse_document`.
- Generation covers slide **titles and bullet text** only — no images, charts, tables, speaker notes, themes, or custom layouts.
- Each `slides` entry needs a `title`; put body lines in `bullets` (a list). `content` (a string) also works for a single slide.
- A created deck lives in the VFS as base64; surfacing/downloading it is the host app's job.
- Verify by parsing back — don't trust the "Created …" message alone.

## References Map

- Read `references/creating.md` before producing a `.pptx` — the `slides` argument shape, structuring a deck, and examples.
- Read `references/reading.md` before parsing a `.pptx` — output modes, large-deck handling, and what is/ isn't extracted.

## Completion criteria

- For reads: slide text extracted and summarized.
- For writes: the `.pptx` exists at the path and its slides were verified by parsing it back.
