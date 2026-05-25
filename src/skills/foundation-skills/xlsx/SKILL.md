---
name: xlsx
description: Use when the user wants to read, create, or revise an Excel spreadsheet (.xlsx) — trackers, ledgers, dashboards, reports, tabular data with rows/columns/sheets. Triggers include "Excel", "spreadsheet", "xlsx", "workbook", "put this in a sheet", "tracker", "export to Excel", or reading the contents of an existing .xlsx. Not for CSV-only flows or Google Sheets.
---

# XLSX Skill

## Purpose

Own Excel work. Two creation paths — pick deliberately:

- **Spec path (default for anything that should look designed or compute)** — write a typed `SpreadsheetSpec` to the artifact filesystem and `render_artifact` it. This is how you get styled headers, banded rows, frozen panes, real number/currency/percent formats, and **summary formulas** (`SUM(amount)` → a live `=SUM(C2:C9)`). Build it **plan-first, in passes**.
- **Quick path (`create_document`)** — one-shot plain cells, no styling or formulas. Use only for throwaway/internal dumps.

For reading an existing `.xlsx`, always use `parse_document` — the model cannot read the binary directly.

## When to use the spec path

Almost always, when the user wants a usable workbook: tracker, budget, ledger, dashboard, report. Any time totals/subtotals or money/percent formatting matter, use the spec — the quick path writes dead values with no formats.

## Spec workflow (plan-first, build in passes)

1. **Clarify scope.** If the sheets, columns, or their types are unclear and it changes the workbook, ask with `ask_question`. Otherwise infer and proceed.
2. **Read the example.** `read_file("/skills/foundation-skills/xlsx/references/spreadsheet.example.json")` — it shows both a column-oriented sheet (with currency, percent, and a summary row) and a cell-oriented notes sheet. Read `references/spec.md` for the full field catalog.
3. **Write the skeleton.** `write_file("/artifacts/new/artifact.json", <spec>)` with the sheet names, columns (and their `type`), and a few placeholder rows. Validates, mints an id, version 1.
4. **Fill in passes.** `edit_file("/artifacts/{id}/artifact.json", ..., current_version=N)` to add the real rows / summary rows / second sheet, reading back after each edit to confirm.
5. **Render.** `render_artifact("/artifacts/{id}/artifact.json")` → writes the `.xlsx` to `/artifacts/{id}/exports/{file_name}`.
6. **Verify.** `parse_document` the export and confirm the cells. Note: parsing reads cached values, so a freshly rendered formula cell may read blank until opened in Excel — check the spec/formula, not just the parse.
7. **Report** the export path + a short summary, not the whole table.

## Two sheet shapes

A sheet is **column-oriented** or **cell-oriented** (a sheet may use either; the example uses one of each):

- **Column-oriented** — declare `columns` (each `{key, label, type, format?, width?}`) and `rows` (dicts keyed by column `key`). Add `summary[]` rows whose `formula` maps a column key to a function over that column (`{"budget": "SUM(budget)"}`) — the renderer rewrites it to a real A1 range. Turn on `banded`, `freeze_header`, and `header_style`.
- **Cell-oriented** — list `cells` with `ref` (A1) or `row`/`col`, plus `value` or `formula`, optional `style`, `hyperlink`, `comment`. Use for free-form layouts (cover sheets, notes, dashboards).

**Column types** drive number formatting: `text`, `number`, `currency`, `percent` (supply the fraction — `0.25` → 25%), `date`, `datetime`, `bool`, `formula`. Override with an explicit `format` (openpyxl code) when needed.

## Theming

Set `theme.color_palette` once and reference `theme.primary` etc. in `header_style.fill`, cell `fill`, `color`, `tab_color`. Pass numbers as numbers (`5000`, not `"5,000"`) so formats and math work.

## Decision rules

- Totals, money, or percent formatting → spec path. A flat value dump for internal use → `create_document` is fine.
- Skeleton (sheets + columns + types) first, then fill rows in passes.
- Pass `current_version` on every artifact `edit_file`.
- Put each logical table on its own column-oriented sheet; use a cell-oriented sheet for notes/assumptions.

## Gotchas

- **Strict keys.** Unknown fields are rejected (e.g. `fill` is valid on a cell, `background_color` is not; `number_fmt` → `number_format`) — the error names the right field.
- A column-oriented sheet needs both `columns` and `rows`; a sheet must define `columns` or `cells` or it's rejected.
- `file_name` must end in `.xlsx`.
- `summary` formulas only rewrite bare column keys: `SUM(amount)`, `AVERAGE(qty)`. For arbitrary cross-cell math, use a cell-oriented `formula` with explicit A1 refs.
- `parse_document` reads cached values — a just-rendered formula reads blank until Excel recalculates; verify the formula in the spec.
- A rendered workbook lives in the VFS as base64; surfacing/downloading it is the host app's job.

## References Map

- `references/spreadsheet.example.json` — a complete, renderable spec (both sheet shapes). Read it before writing your first spec.
- `references/spec.md` — full field catalog: sheets, columns, types, summary formulas, cells, styles.
- `references/creating.md` — the quick `create_document` path for throwaway dumps.
- `references/reading.md` — parsing an existing `.xlsx`: `sheet`/`max_rows`, output modes, the formula caveat.

## Completion criteria

- For reads: the relevant sheet/rows extracted and summarized.
- For writes: the `.xlsx` export exists under `/artifacts/{id}/exports/`, and its cells/formulas were verified against the spec.
