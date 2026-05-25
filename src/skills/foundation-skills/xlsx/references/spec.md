# SpreadsheetSpec — field catalog

The full structure of a `SpreadsheetSpec`. Unknown fields are rejected, so use these exact names. See `spreadsheet.example.json` for a complete worked example.

## Envelope

```jsonc
{
  "artifact_type": "spreadsheet",   // required, literal
  "schema_version": "1.0",          // optional
  "title": "…",                     // required
  "file_name": "name.xlsx",         // required, MUST end in .xlsx
  "metadata": { … },                // optional
  "theme": { "color_palette": { … } },  // optional; reference as "theme.<key>"
  "sheets": [ <Sheet>, … ]          // required, ≥1
}
```

Shared scalar types: **ColorRef** (`"#RRGGBB"` or `"theme.primary"`) and **Length** (number of points, or `"12pt"`/`"1in"`). Palette keys: primary, accent, neutral, text, bg, muted, success, warning, danger, info.

## Sheet

A sheet is **column-oriented**, **cell-oriented**, or both. It must define `columns` (with `rows`) or `cells`, or it's rejected.

```jsonc
{
  "name": "Expenses",          // required; sanitized to ≤31 chars, no []:*?/\
  // shared
  "freeze": "B2",              // explicit freeze pane (overrides freeze_header)
  "tab_color": "theme.primary",
  "column_widths": { "A": 40, "B": 20 },

  // column-oriented
  "columns": [ <Column> ],
  "rows": [ { "<key>": value, … } ],
  "summary": [ <SummaryRow> ],
  "banded": true,
  "band_color": "#F2F2F2",
  "header_style": <CellStyle>,
  "freeze_header": true,       // freezes row 1 (defaults true for column sheets)

  // cell-oriented
  "cells": [ <Cell> ],
  "merges": [ { "range": "A1:C1" } ]
}
```

### Column

```jsonc
{ "key": "amount",            // required; row dicts are keyed by this
  "label": "Amount",          // header text (defaults to key)
  "type": "currency",         // text|number|currency|percent|date|datetime|bool|formula
  "format": "#,##0.00",       // optional openpyxl number-format override
  "width": 14,                // optional, in characters
  "style": <CellStyle> }
```

- `type` drives the number format: `currency` → `$#,##0.00`, `percent` → `0.0%` (supply the **fraction**, `0.25` = 25%), `date` → `yyyy-mm-dd`, etc.
- `type: "formula"` writes the cell value as a formula (leading `=` optional).

### SummaryRow

```jsonc
{ "label": "Total",
  "formula": { "amount": "SUM(amount)", "qty": "AVERAGE(qty)" },
  "style": <CellStyle> }
```

`formula` maps a column `key` to a function over that column's data range. `SUM(amount)` is rewritten to a real A1 range like `=SUM(C2:C9)`. Only bare column keys are rewritten — for cross-cell math use a cell-oriented `formula` with explicit A1 refs.

### Cell

```jsonc
{ "ref": "A1",                // A1 address, OR row+col (1-based)
  "row": 1, "col": 1,
  "value": "…",               // literal value
  "formula": "=B2+C2",        // formula (leading = optional); overrides value
  "style": <CellStyle>,
  "hyperlink": "https://…",
  "comment": "…" }
```

## CellStyle

All optional: `bold`, `italic`, `underline` (bool); `font_family` (str); `font_size` (Length); `color`, `fill`, `border_color` (ColorRef); `align` (`left|center|right|justify`); `valign` (`top|center|bottom`); `number_format` (str); `wrap_text` (bool); `border` (`none|thin|medium|thick|box|bottom|top`).

## Common mistakes the validator catches

- `fill` is the cell background on a cell/header; `background_color` is **not** a cell field.
- `number_fmt` → `number_format`; `freeze_panes`/`frozen` → `freeze`.
- A column-oriented sheet with `columns` but no `rows`, or a sheet with neither `columns` nor `cells`.
- `file_name` without `.xlsx`.
- A percent column with `25` instead of `0.25`.
