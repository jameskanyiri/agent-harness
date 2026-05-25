"""SpreadsheetSpec -> .xlsx (openpyxl).

Supports both sheet shapes from the schema:
- column-oriented: declared columns + rows, per-type number formats, banded fills,
  frozen header, and summary rows whose `SUM(amount)` formulas are rewritten to real
  A1 ranges (`=SUM(C2:C9)`).
- cell-oriented: explicit cells by A1 or row/col, formulas, styles, merges, hyperlinks.
Charts / pivots / conditional formatting are deferred.
"""

from __future__ import annotations

import re
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import coordinate_to_tuple

from ..theme import (
    length_to_pt,
    resolve_color_hex,
    theme_font,
)

# Number-format codes per column type.
_TYPE_FORMATS = {
    "text": "General",
    "number": "#,##0.00",
    "currency": '"$"#,##0.00',
    "percent": "0.0%",
    "date": "yyyy-mm-dd",
    "datetime": "yyyy-mm-dd hh:mm",
    "bool": "General",
    "formula": "General",
}

_ALIGN_MAP = {"left": "left", "center": "center", "right": "right", "justify": "justify"}
_VALIGN_MAP = {"top": "top", "center": "center", "bottom": "bottom"}

_DEFAULT_HEADER_FILL = "263248"
_DEFAULT_BAND_FILL = "F2F2F2"


def _theme_dict(spec) -> dict | None:
    return spec.theme.model_dump() if spec.theme else None


def render_spreadsheet(spec, files: dict) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    theme = _theme_dict(spec)
    base_font = theme_font(theme)

    for sheet in spec.sheets:
        ws = wb.create_sheet(title=_safe_title(sheet.name))
        if sheet.tab_color:
            hex_color = resolve_color_hex(sheet.tab_color, theme)
            if hex_color:
                ws.sheet_properties.tabColor = hex_color
        if sheet.cells:
            _render_cells(ws, sheet, theme, base_font)
        if sheet.columns:
            _render_columns(ws, sheet, theme, base_font)
        _apply_freeze(ws, sheet)
        _apply_widths(ws, sheet)
        _apply_merges(ws, sheet)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _safe_title(name: str) -> str:
    # Excel sheet titles: <=31 chars, none of []:*?/\
    clean = re.sub(r"[\[\]:*?/\\]", " ", name).strip()
    return clean[:31] or "Sheet"


# ── column-oriented ──────────────────────────────────────────────────────────

def _render_columns(ws, sheet, theme: dict | None, base_font: str) -> None:
    cols = sheet.columns
    header_style = sheet.header_style.model_dump() if sheet.header_style else {}
    header_fill_hex = resolve_color_hex(header_style.get("fill"), theme) or \
        resolve_color_hex("theme.primary", theme, _DEFAULT_HEADER_FILL)
    header_font_color = resolve_color_hex(header_style.get("color"), theme, "FFFFFF")

    # Header row (row 1)
    for c, col in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=c, value=col.label or col.key)
        cell.font = Font(name=base_font, bold=True, color=header_font_color)
        if header_fill_hex:
            cell.fill = PatternFill("solid", fgColor=header_fill_hex)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    band_hex = resolve_color_hex(sheet.band_color, theme) or _DEFAULT_BAND_FILL

    # Data rows
    rows = sheet.rows or []
    first_data_row = 2
    for r_off, row in enumerate(rows):
        r = first_data_row + r_off
        banded = sheet.banded and (r_off % 2 == 1)
        for c, col in enumerate(cols, start=1):
            cell = ws.cell(row=r, column=c)
            _write_value(cell, row.get(col.key), col)
            cell.font = Font(name=base_font)
            cell.number_format = col.format or _TYPE_FORMATS.get(col.type, "General")
            _apply_cell_style(cell, col.style, theme, base_font)
            if banded:
                cell.fill = PatternFill("solid", fgColor=band_hex)

    last_data_row = first_data_row + len(rows) - 1

    # Summary rows
    if sheet.summary:
        key_to_col_idx = {col.key: i + 1 for i, col in enumerate(cols)}
        summary_start = last_data_row + 1
        for s_off, summ in enumerate(sheet.summary):
            r = summary_start + s_off
            if summ.label:
                ws.cell(row=r, column=1, value=summ.label).font = Font(name=base_font, bold=True)
            for key, formula in summ.formula.items():
                c = key_to_col_idx.get(key)
                if not c:
                    continue
                rewritten = _rewrite_formula(formula, key_to_col_idx, first_data_row, last_data_row)
                cell = ws.cell(row=r, column=c, value=rewritten)
                cell.font = Font(name=base_font, bold=True)
                # Mirror the column's number format on the summary cell.
                col = cols[c - 1]
                cell.number_format = col.format or _TYPE_FORMATS.get(col.type, "General")
                _apply_cell_style(cell, summ.style, theme, base_font)


_FORMULA_FN_RE = re.compile(r"\b([A-Z]+)\s*\(\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\)")


def _rewrite_formula(formula: str, key_to_col_idx: dict[str, int], first_row: int, last_row: int) -> str:
    """Rewrite `SUM(amount)` -> `=SUM(C2:C9)` using the column's letter + data range."""
    def repl(m: re.Match) -> str:
        fn, key = m.group(1), m.group(2)
        col_idx = key_to_col_idx.get(key)
        if not col_idx:
            return m.group(0)
        letter = get_column_letter(col_idx)
        return f"{fn}({letter}{first_row}:{letter}{last_row})"

    body = _FORMULA_FN_RE.sub(repl, formula)
    return body if body.startswith("=") else f"={body}"


def _write_value(cell, value, col) -> None:
    if value is None:
        return
    if col.type == "formula" and isinstance(value, str):
        cell.value = value if value.startswith("=") else f"={value}"
        return
    if col.type == "percent" and isinstance(value, (int, float)):
        cell.value = value  # author supplies the fraction (0.25 -> 25%)
        return
    cell.value = value


# ── cell-oriented ────────────────────────────────────────────────────────────

def _render_cells(ws, sheet, theme: dict | None, base_font: str) -> None:
    for spec_cell in sheet.cells:
        r, c = _resolve_addr(spec_cell)
        cell = ws.cell(row=r, column=c)
        if spec_cell.formula:
            f = spec_cell.formula
            cell.value = f if f.startswith("=") else f"={f}"
        elif spec_cell.value is not None:
            cell.value = spec_cell.value
        cell.font = Font(name=base_font)
        _apply_cell_style(cell, spec_cell.style, theme, base_font)
        if spec_cell.hyperlink:
            cell.hyperlink = spec_cell.hyperlink
            cell.style = "Hyperlink"
        if spec_cell.comment:
            from openpyxl.comments import Comment
            cell.comment = Comment(spec_cell.comment, "agent")


def _resolve_addr(spec_cell) -> tuple[int, int]:
    if spec_cell.ref:
        return coordinate_to_tuple(spec_cell.ref)  # (row, col)
    return spec_cell.row, spec_cell.col


# ── shared styling ───────────────────────────────────────────────────────────

def _apply_cell_style(cell, style, theme: dict | None, base_font: str) -> None:
    if style is None:
        return
    s = style.model_dump() if hasattr(style, "model_dump") else style
    font_kwargs = {"name": s.get("font_family") or base_font}
    if s.get("bold") is not None:
        font_kwargs["bold"] = s["bold"]
    if s.get("italic") is not None:
        font_kwargs["italic"] = s["italic"]
    if s.get("underline"):
        font_kwargs["underline"] = "single"
    if s.get("font_size") is not None:
        font_kwargs["size"] = length_to_pt(s["font_size"], 11)
    color = resolve_color_hex(s.get("color"), theme)
    if color:
        font_kwargs["color"] = color
    cell.font = Font(**font_kwargs)

    fill = resolve_color_hex(s.get("fill"), theme)
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)

    if s.get("number_format"):
        cell.number_format = s["number_format"]

    align_kwargs = {}
    if s.get("align") in _ALIGN_MAP:
        align_kwargs["horizontal"] = _ALIGN_MAP[s["align"]]
    if s.get("valign") in _VALIGN_MAP:
        align_kwargs["vertical"] = _VALIGN_MAP[s["valign"]]
    if s.get("wrap_text"):
        align_kwargs["wrap_text"] = True
    if align_kwargs:
        cell.alignment = Alignment(**align_kwargs)

    border = s.get("border")
    if border and border != "none":
        side = Side(style=("thin" if border in ("box", "bottom", "top") else border),
                    color=resolve_color_hex(s.get("border_color"), theme, "000000"))
        if border == "bottom":
            cell.border = Border(bottom=side)
        elif border == "top":
            cell.border = Border(top=side)
        else:
            cell.border = Border(left=side, right=side, top=side, bottom=side)


def _apply_freeze(ws, sheet) -> None:
    if sheet.freeze:
        ws.freeze_panes = sheet.freeze
    elif sheet.columns and sheet.freeze_header:
        ws.freeze_panes = "A2"


def _apply_widths(ws, sheet) -> None:
    # Explicit per-letter widths.
    if sheet.column_widths:
        for letter, width in sheet.column_widths.items():
            ws.column_dimensions[letter].width = width
    # Per-column widths from the column specs.
    if sheet.columns:
        for i, col in enumerate(sheet.columns, start=1):
            if col.width is not None:
                ws.column_dimensions[get_column_letter(i)].width = col.width


def _apply_merges(ws, sheet) -> None:
    if sheet.merges:
        for m in sheet.merges:
            try:
                ws.merge_cells(m.range)
            except (ValueError, KeyError):
                continue
