# Reading a .docx with `parse_document`

`parse_document(file_path, output="markdown", format_hint=None)`

The model cannot read a `.docx` binary via `read_file` — `parse_document` extracts its text content.

## Output modes

- `output="markdown"` (default) — headings as `#`, paragraphs as text, tables as pipe tables. Best for reasoning and for round-tripping into `create_document`.
- `output="text"` — plain text (headings/paragraphs as lines, tables tab-separated). Use when you only need the words.
- `output="json"` — `{"paragraphs": [{type, level, text}], "tables": [{headers, rows}]}`. Use when you need structure programmatically (e.g. to pull a specific table).

## Large documents

If the extracted content is big, `parse_document` saves it to `/parsed_documents/<name>.md` (or `.json`) in the VFS and returns a **preview + path**. Then `read_file` that path with `offset`/`limit` to page through it. Don't try to pull the whole thing into one message — summarize the relevant parts.

## What is / isn't extracted

- **Extracted**: paragraph text, heading levels (from the paragraph's style), and table cells.
- **Not extracted**: images, charts, comments, tracked changes, headers/footers, and styling (bold/color/fonts). If the user asks about those, say they aren't available through this tool.

## Tips

- Pass `format_hint="docx"` if the file lacks a `.docx` extension or the type is ambiguous.
- To "edit" a doc: parse with `output="markdown"`, revise that markdown, then `create_document` a new `.docx` (see `creating.md`).
