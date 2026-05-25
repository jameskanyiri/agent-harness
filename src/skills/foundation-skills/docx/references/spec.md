# DocumentSpec — field catalog

The full structure of a `DocumentSpec`. The validator forbids unknown fields, so use these exact names. See `document.example.json` for a complete worked example.

## Envelope

```jsonc
{
  "artifact_type": "document",      // required, literal
  "schema_version": "1.0",          // optional, defaults to "1.0"
  "title": "…",                     // required
  "file_name": "name.docx",         // required, MUST end in .docx
  "metadata": { … },                // optional, free-form
  "theme": { … },                   // optional (see Theme)
  "page": { … },                    // optional (see Page)
  "body": [ <Block>, … ]            // required, the document content
}
```

## Theme

```jsonc
{
  "font_family": "Aptos",
  "font_family_heading": "Aptos Display",
  "font_size_base": "11pt",
  "color_palette": {
    // all optional; reference any as "theme.<key>"
    "primary": "#1A3D5C", "accent": "#D8A24A", "neutral": "#7C7C7C",
    "text": "#1F1F1F", "bg": "#FFFFFF", "muted": "#7C7C7C",
    "success": "#1F8A4C", "warning": "#D4A017", "danger": "#C0392B", "info": "#2F80ED"
  }
}
```

- **ColorRef** (anywhere a color is taken): `"#RRGGBB"`, `"#RRGGBBAA"`, or a token `"theme.primary"`.
- **Length** (sizes, widths, margins): a number (points) or a string `"12pt"`, `"1in"`, `"2cm"`, `"10px"`, `"1.5em"`.

## Page

```jsonc
{ "size": "letter|a4|legal|tabloid", "orientation": "portrait|landscape",
  "margins": { "top": "1in", "bottom": "1in", "left": "1in", "right": "1in" } }
```

## Style (on most blocks / runs)

All optional: `bold`, `italic`, `underline`, `strikethrough` (bool); `font_family` (str); `font_size` (Length); `color`, `background_color` (ColorRef); `align` (`left|center|right|justify`); `case` (`none|upper|lower|title|capitalize`); `line_spacing` (number); `space_before`, `space_after` (Length).

## Rich text

Any `text` field is **either** a plain string **or** a list of inline spans:

- `{"type": "text", "text": "…", "style": {…}}`
- `{"type": "link", "text": "…", "href": "https://…", "style": {…}}`
- `{"type": "code", "text": "…"}`
- `{"type": "break"}`
- `{"type": "math", "latex": "…"}` — best-effort literal in v1

## Blocks (`body[]`), discriminated by `type`

| `type` | key fields |
|---|---|
| `heading` | `level` (1–6), `text`, `style?` |
| `paragraph` | `text`, `style?` |
| `bullet_list` / `numbered_list` / `checklist` | `items: [ListItem]` |
| `table` | `columns`, `rows`, `banded?`, `header_style?`, `row_style?`, `band_color?`, `footer_rows?`, `merged_cells?`, `caption?` |
| `callout` | `variant` (info/success/warning/danger/neutral/accent), `title?`, `body: [Block]` |
| `blockquote` | `text`, `attribution?`, `style?` |
| `code_block` | `code`, `language?` |
| `divider` | — |
| `page_break` | — |
| `image` | one of `vfs_path` / `data_url` / `url`; `width?`, `height?`, `align?`, `caption?` |
| `signature_block` | `lines: [{name?, role?, label?, date_label?}]`, `columns?` (1–4) |
| `toc` | `title?`, `max_level?` |
| `columns` | `columns: [[Block], …]` (v1 flattens to sequential blocks) |
| `equation` | `latex` (placeholder render in v1) |
| `chart` | `chart_type`, `title?`, `series?`, `categories?` (placeholder render in v1) |

**ListItem**: `{ "text": <RichText>, "checked"?: bool (checklists), "children"?: [ListItem], "style"?: Style }`.

**TableColumn**: `{ "key": "…", "label"?: <RichText>, "width"?: <Length>, "align"?, "style"?: Style }`. Each `rows[]` entry is a dict keyed by column `key`; a cell value may be a string, number, bool, null, or a list of inline spans.

**MergedCell**: `{ "row": 0, "col": 0, "row_span": 1, "col_span": 1 }` (0-based, includes the header row as row 0).

## Common mistakes the validator catches

- `font` → use `font_family`; `size` → `font_size`; `fill` → `background_color`; `colour` → `color`.
- `content`/`blocks` at the top level → use `body`.
- `file_name` without `.docx`.
- A bare color word like `"red"` → use a hex or a `theme.*` token.
