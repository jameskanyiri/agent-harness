# Reading an .xlsx with `parse_document`

`parse_document(file_path, output="markdown", sheet=None, max_rows=None, format_hint=None)`

The model cannot read an `.xlsx` binary via `read_file` — `parse_document` extracts the cell values.

## Scoping a large workbook

- `sheet="Pipeline"` — parse a single sheet by name instead of the whole workbook. If you don't know the sheet names, parse once without `sheet` to list them, then drill in.
- `max_rows=100` — cap rows per sheet so a huge sheet doesn't blow the budget. Read more later if needed.
- If output is still large, it's offloaded to `/parsed_documents/<name>.md` (or `.json`) and a preview + path is returned — `read_file` that path with `offset`/`limit`.

## Output modes

- `output="markdown"` (default) — each sheet as `## <name>` followed by a pipe table. Good for reasoning and round-tripping.
- `output="text"` — sheets as `[name]` + tab-separated rows.
- `output="json"` — `{"<sheet>": [[row], [row], ...]}`. Use when you need to process cells programmatically.

## The formula caveat

Parsing uses `data_only=True`, so a cell containing a formula reads as its **last cached computed value** — or blank if the workbook was never opened/recalculated by Excel. You see values, not formulas. Don't infer formulas from values, and warn the user if a formula-heavy sheet shows blanks.

## Tips

- Pass `format_hint="xlsx"` if the extension is missing/ambiguous.
- To "edit" a workbook: parse with `output="markdown"` or `json`, rebuild the rows, then `create_document` a new `.xlsx` (see `creating.md`).
