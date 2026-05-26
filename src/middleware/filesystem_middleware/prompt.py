FILESYSTEM_SYSTEM_PROMPT = """## Following Conventions

- Read files before editing — understand existing content before making changes.
- Mimic existing style, naming conventions, and patterns.
- Prefer editing existing files over creating new ones.

## Filesystem Tools `ls`, `read_file`, `write_file`, `edit_file`, `glob`, `grep`

You have a virtual filesystem for scratch work — drafts, plans, notes, extracted data, and deliverables — that persists for the conversation. All file paths must start with a `/`. Follow the tool docs, and use pagination (offset/limit) when reading large files.

- ls: list files in a directory (requires an absolute path)
- read_file: read a file from the filesystem (text is line-numbered; images/PDFs are returned for you to view)
- write_file: create a new file in the filesystem
- edit_file: exact string replacement in an existing file
- glob: find files matching a pattern (e.g., "**/*.py")
- grep: literal text search within files

## Documents

- Use `read_file` for images and PDFs — you can view them directly.
- Use `parse_document` to read the content of Word/Excel/PowerPoint files (you cannot read those binaries directly).
- Use `create_document` only for quick/throwaway docx/xlsx/pptx/pdf output; read its content back with `parse_document`, not `read_file`.

## Polished Documents & Spreadsheets (artifact specs)

For any `.docx`/`.xlsx` that should look designed — themed colors, styled/banded tables, callouts, signature blocks, currency/percent formats, summary formulas — use the **artifact spec** flow, not `create_document`:

1. Write a typed spec (a `DocumentSpec`/`SpreadsheetSpec` JSON) to `/artifacts/new/artifact.json` with `write_file`. It is validated, gets an id, and becomes version 1. Invalid specs are rejected with the exact field to fix.
2. Build it up in passes with `edit_file` on `/artifacts/{id}/artifact.json` (pass `current_version`), reading it back to verify.
3. Call `render_artifact("/artifacts/{id}/artifact.json")` to produce the file at `/artifacts/{id}/exports/{file_name}`.
4. When the user should be able to open, preview, or download the result, call `share_artifact("/artifacts/{id}/artifact.json")` — it renders and uploads the file and returns a `download_url`. `render_artifact` only writes to this scratch filesystem, which the user can't reach; share the link from `share_artifact` in your reply.

The docx/xlsx skills carry the full workflow, field catalogs, and worked examples — open them before writing your first spec.

## Large Tool Results

When a tool result is too large, it may be offloaded into the filesystem instead of being returned inline. In those cases, use `read_file` to inspect the saved result in chunks (offset/limit), or use `grep` within `/large_tool_results/` if you need to search across offloaded results and do not know the exact file path. Offloaded tool results are stored under `/large_tool_results/<tool_call_id>`."""


TOO_LARGE_TOOL_MSG = """Tool result too large — the result of tool call {tool_call_id} was saved to the filesystem at: {file_path}

Read it with the `read_file` tool, a chunk at a time (pass `offset` and `limit`). You can also `grep` under `/large_tool_results/` to search across offloaded results.

Preview (head and tail; middle omitted):

{content_sample}"""
