# Creating a .docx with `create_document`

> **This is the quick path — plain markdown → an unstyled `.docx`.** For any polished
> deliverable (themes, styled/banded tables, callouts, signature blocks), use the
> **spec path** instead: write a `DocumentSpec` and `render_artifact` it. See `spec.md`
> and `document.example.json`. Use `create_document` only for throwaway/internal drafts.

`create_document(file_path, format="docx", content=..., content_from=..., title=..., tables=...)`

## Markdown → Word mapping

The `content` string is parsed line by line:

| Markdown | Word element |
|---|---|
| `# Heading` … `###### Heading` | Heading levels 1–6 |
| `- item` or `* item` | Bullet list item |
| `\| a \| b \|` with a `\|---\|` separator row | A real table |
| anything else (non-empty line) | A paragraph |
| blank line | paragraph break |

`title` (optional) is added as a top (level-0) heading before the body.

## Examples

**Report from inline markdown:**
```
create_document(
  file_path="/q3-report.docx",
  format="docx",
  title="Q3 Business Review",
  content="""## Summary

Revenue grew 12% QoQ, driven by enterprise renewals.

## Highlights

- Closed 8 enterprise deals
- Churn fell to 3%

## Risks

- Two large renewals slip to Q4
""",
  activity="Drafting the Q3 report",
)
```

**From an existing VFS draft:** write the body with `write_file("/draft.md", ...)`, iterate, then
```
create_document(file_path="/q3-report.docx", format="docx", content_from="/draft.md", activity="Exporting the report")
```

**Structured tables** via the `tables` argument — `[{"headers": [...], "rows": [[...], ...]}]`:
```
create_document(
  file_path="/pricing.docx", format="docx", title="Pricing",
  content="See the table below.",
  tables=[{"headers": ["Plan", "Price", "Seats"],
           "rows": [["Team", "$99", "10"], ["Business", "$299", "50"]]}],
  activity="Building the pricing sheet",
)
```

## Tips

- Lead with structure (headings/bullets/tables); a wall of prose produces a flat document.
- Prefer the `tables` argument over hand-written pipe tables for anything beyond a few rows — it's less error-prone.
- Keep one source of truth: if you drafted in the VFS, use `content_from` rather than re-pasting.

## Limitations

- No images, headers/footers, page numbers, or custom fonts/styles — text, headings, bullets, and tables only.
- No in-place edit: to change an existing file, parse it, revise the markdown, and recreate.
