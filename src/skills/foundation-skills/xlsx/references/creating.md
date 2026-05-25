# Creating an .xlsx with `create_document`

> **This is the quick path — plain cells, no styling, formats, or formulas.** For any
> usable workbook (currency/percent formats, banded rows, frozen header, summary
> formulas), use the **spec path** instead: write a `SpreadsheetSpec` and
> `render_artifact` it. See `spec.md` and `spreadsheet.example.json`. Use
> `create_document` only for throwaway value dumps.

`create_document(file_path, format="xlsx", sheets=..., tables=...)`

## The `sheets` argument (preferred)

A list of sheet specs, one dict per tab: `[{"name": str, "rows": [[...], [...]]}]`. The **first row is the header**; remaining rows are data.

```
create_document(
  file_path="/pipeline.xlsx",
  format="xlsx",
  sheets=[
    {"name": "Pipeline",
     "rows": [["Deal", "Stage", "Value"],
              ["Acme", "Won", 5000],
              ["Globex", "Negotiation", 12000]]},
    {"name": "Summary",
     "rows": [["Metric", "Value"], ["Total open", 12000], ["Won", 5000]]},
  ],
  activity="Building the pipeline tracker",
)
```

## The `tables` argument (single sheet shortcut)

If you pass `tables=[{"headers": [...], "rows": [[...]]}]` and no `sheets`, the headers + rows are written to a default `Sheet1`. Use `sheets` when you need named tabs or more than one sheet.

## Value types

- Pass **numbers as numbers** (`5000`, `12.5`) when the value is numeric — not `"5,000"` or `"$5000"`. String-formatted numbers can't be summed downstream.
- Dates/text: pass as strings.
- Keep each sheet's rows rectangular (same number of columns) for clean output.

## Limitations

- Plain cell values only — **no formulas**, number formats (currency/percent/date), styles, merged cells, frozen panes, charts, or conditional formatting.
- No in-place edit: to change a workbook, parse it, rebuild the rows, and recreate.
- If the user needs formulas/formatting/charts, say those aren't supported by this tool (they'd require a sandbox + a library like openpyxl).
