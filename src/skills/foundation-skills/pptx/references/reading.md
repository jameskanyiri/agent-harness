# Reading a .pptx with `parse_document`

`parse_document(file_path, output="markdown", format_hint=None)`

The model cannot read a `.pptx` binary via `read_file` — `parse_document` extracts the slide text.

## Output modes

- `output="markdown"` (default) — each slide as `## Slide N` followed by its text lines. Good for reasoning and round-tripping into `create_document`.
- `output="text"` — slides as `[Slide N]` + text lines.
- `output="json"` — `{"slides": [{"slide": N, "text": [..lines..]}]}`. Use when you need slide structure programmatically.

## Large decks

If the extracted text is big, it's offloaded to `/parsed_documents/<name>.md` (or `.json`) and a preview + path is returned — `read_file` that path with `offset`/`limit` to page through it.

## What is / isn't extracted

- **Extracted**: text from each slide's text frames (titles and body text), per slide, in order.
- **Not extracted**: images, charts, tables, speaker notes, slide layouts/themes, and animations. If the user asks about those, say they aren't available through this tool.

## Tips

- Pass `format_hint="pptx"` if the extension is missing/ambiguous.
- To "edit" a deck: parse with `output="markdown"`, rebuild the slides as a `slides` list, then `create_document` a new `.pptx` (see `creating.md`).
