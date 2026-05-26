"""Model-facing descriptions for the filesystem tools.

Modeled on the deepagents filesystem tool descriptions for robustness, adapted
to this in-state virtual filesystem.
"""

LS_TOOL_DESCRIPTION = """Lists files and directories directly under a path in the virtual filesystem.

This is useful for exploring the filesystem and finding the right file to read or edit.
You should almost ALWAYS use this tool before using the read_file or edit_file tools.

Returns immediate children only (not recursive): file paths, and subdirectories with a trailing `/`. All paths are absolute and start with `/`."""

READ_FILE_TOOL_DESCRIPTION = """Reads a file from the virtual filesystem.

If the user provides a path, assume it is valid. It is okay to read a file that does not exist; an error will be returned.

Usage:
- By default it reads from the beginning of the file. **For large files, use pagination** with `offset` and `limit` (both in lines) to avoid context overflow — e.g. `read_file(path, limit=100)` to scan structure, then `read_file(path, offset=100, limit=200)` for the next section.
- Results are returned in `cat -n` format, with line numbers starting at 1.
- Lines longer than 5,000 characters are split with continuation markers (e.g. 5.1, 5.2). When you set a limit, those continuation lines count toward it.
- If a file exists but is empty, you receive a system-reminder warning in place of contents.
- You can call multiple tools in one response — speculatively read several relevant files as a batch.
- Image and PDF files are returned as multimodal content blocks you can view directly. Do NOT pass `offset`/`limit` for binary reads (pagination is text-only).
- ALWAYS make sure a file has been read before editing it."""

WRITE_FILE_TOOL_DESCRIPTION = """Writes a NEW file to the virtual filesystem.

Usage:
- Creates a new file with the full content you provide — this is a single call, there is no follow-up to fill it in later.
- Errors if the path already exists (read it and use `edit_file` instead) or if the content is empty.
- ALWAYS prefer editing an existing file (`edit_file`) over creating a new one when possible.
- Paths must be absolute (start with `/`)."""

EDIT_FILE_TOOL_DESCRIPTION = """Performs exact string replacements in an existing file.

Usage:
- You must read the file before editing. This tool errors if you edit a file you haven't read (or just created with write_file) earlier in the conversation, so your `old_string` reflects its exact current content.
- Preserve the exact indentation (tabs/spaces) from the read output. Never include the `cat -n` line-number prefixes in `old_string` or `new_string`.
- `old_string` must be unique in the file, or the edit is rejected — add surrounding context to disambiguate, or pass `replace_all=True` to replace every occurrence.
- Errors if the file is missing or `old_string` is not found.
- ALWAYS prefer editing existing files over creating new ones. Only use emojis if the user explicitly requests it."""

GLOB_TOOL_DESCRIPTION = """Find files whose path matches a glob pattern.

Supports standard glob patterns: `*` (any characters), `**` (any directories), `?` (single character). Returns matching absolute paths, most recently modified first.

Examples:
- `**/*.py` — all Python files
- `*.txt` — text files in root
- `/notes/**/*.md` — markdown files under /notes"""

GREP_TOOL_DESCRIPTION = """Search for a text pattern across files.

Searches for literal text (NOT regex) and returns results per `output_mode`. Special characters like parentheses, brackets, and pipes are treated as literal characters, not regex operators.

- `output_mode`: `files_with_matches` (default — matching paths), `content` (matching lines with line numbers), or `count` (matches per file).
- Optionally restrict to a `path` and/or a filename `glob`.

Examples:
- Search all files: `grep(pattern="TODO")`
- Markdown only: `grep(pattern="deadline", glob="*.md")`
- Show matching lines: `grep(pattern="error", output_mode="content")`
- Literal special chars: `grep(pattern="def __init__(self):")`"""

PARSE_DOCUMENT_TOOL_DESCRIPTION = """Extract the readable content of a Word, Excel, PowerPoint, or PDF file already in the filesystem.

The model cannot read xlsx/docx/pptx binaries directly — use this to turn them into text/markdown/json it can reason over. (Images and PDFs can also be viewed directly with `read_file`; use this when you want extracted text instead.)

- `output`: `markdown` (default), `text`, `json`, or `structure`.
- `output="structure"` (docx only): returns the document's VISUAL DESIGN as JSON — `theme` color palette, default + `Heading1..9` and named-style fonts/colors/sizes, `page` geometry (size + margins, inches), table fill colors, and image count. This is how you lift a template's branding (colors + fonts + layout) to mirror it; the other modes return body text only and do NOT include styling.
- `format_hint`: force a format (`docx`/`xlsx`/`pptx`/`pdf`) if the extension is missing or ambiguous.
- Excel only: `sheet` to parse one sheet, `max_rows` to cap rows.

If the extracted content is large, it is saved to `/parsed_documents/<name>` and a preview + path is returned — read it back in chunks with `read_file` (offset/limit)."""

CREATE_DOCUMENT_TOOL_DESCRIPTION = """Generate a Word, Excel, PowerPoint, or PDF document and save it into the filesystem.

- `format`: `docx` (default), `xlsx`, `pptx`, or `pdf`.
- `content`: markdown body (headings `#`, bullets `- `, pipe tables). Used for docx/pdf, and for pptx when no `slides` are given.
- `content_from`: read the markdown body from an existing filesystem path instead of inline `content`.
- `title`: optional document/first-slide title.
- Structured input: `tables` (`[{headers, rows}]`) for docx/xlsx; `sheets` (`[{name, rows}]`) for xlsx; `slides` (`[{title, bullets}]`) for pptx.

The created file is stored at `file_path` as a binary deliverable. The model can't re-read the binary directly — use `parse_document` to read its content back."""

RENDER_ARTIFACT_TOOL_DESCRIPTION = """Render a validated artifact spec into a polished, on-brand .docx/.xlsx.

This is the high-quality path for documents and spreadsheets — use it (not `create_document`) whenever output should look designed: themed colors, styled/banded tables, callouts, signature blocks, currency/percent formatting, summary formulas, frozen panes.

Workflow (see the docx/xlsx skills for the full plan-first process):
1. Write a spec to `/artifacts/new/artifact.json` with `write_file` — it is validated, gets an id, and becomes version 1.
2. Build it up in passes with `edit_file` (pass `current_version`), reading it back to verify.
3. Call `render_artifact(file_path="/artifacts/{id}/artifact.json")` to produce the file.

- Validates the spec first; on errors, returns the exact field paths to fix (with "did you mean" hints) and renders nothing.
- On success, writes the rendered binary to `/artifacts/{id}/exports/{file_name}` and returns that path + byte size.
- Re-render any time after editing the spec; the export is overwritten."""

SHARE_ARTIFACT_TOOL_DESCRIPTION = """Render an artifact spec and share it as a downloadable file the user can open.

Use this when the user wants to *see, download, or preview* a finished document/spreadsheet — `render_artifact` only writes the file into the agent's scratch filesystem, which the user can't open. `share_artifact` renders the spec, uploads the file, and returns a real `download_url` to put in your reply.

- `file_path`: the artifact spec path `/artifacts/{id}/artifact.json` (NOT a version or export path). Write/validate the spec first with `write_file` / `edit_file`.
- Re-renders fresh from the current spec each call, so it always reflects your latest edits.
- On success returns JSON `{ ok: true, file_name, mime_type, download_url, size_bytes, expires_in_seconds, ... }`. Give the user the link; it expires after a few days.
- On failure returns `{ ok: false, code, error }` (e.g. `invalid_spec`, `render_failed`, `permission_denied`). Fix the spec or surface the error."""
