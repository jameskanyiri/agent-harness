"""DocumentSpec -> .docx (python-docx).

Walks the validated spec block-by-block. Styling resolves through `theme.py`
(palette tokens, lengths), so `theme.primary` and `"12pt"` behave the same here as
in the spreadsheet renderer. Unsupported/placeholder blocks render a labeled note
rather than failing, so a partial spec still produces a file.
"""

from __future__ import annotations

import base64
from io import BytesIO

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from ..theme import (
    DEFAULT_FONT_SIZE_PT,
    length_to_inches,
    length_to_pt,
    resolve_color_hex,
    theme_font,
    theme_heading_font,
)

_ALIGN_MAP = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}

_PAGE_SIZES_IN = {
    "letter": (8.5, 11.0),
    "a4": (8.27, 11.69),
    "legal": (8.5, 14.0),
    "tabloid": (11.0, 17.0),
}

_VARIANT_TOKEN = {
    "info": "info",
    "success": "success",
    "warning": "warning",
    "danger": "danger",
    "neutral": "neutral",
    "accent": "accent",
}


def _theme_dict(spec) -> dict | None:
    return spec.theme.model_dump() if spec.theme else None


def render_document(spec, files: dict) -> bytes:
    doc = Document()
    theme = _theme_dict(spec)
    _apply_defaults(doc, theme)
    _apply_page(doc, getattr(spec, "page", None))

    for block in spec.body:
        _render_block(doc, block, theme, files)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ── defaults & page setup ────────────────────────────────────────────────────

def _apply_defaults(doc: Document, theme: dict | None) -> None:
    style = doc.styles["Normal"]
    style.font.name = theme_font(theme)
    base_pt = length_to_pt(theme.get("font_size_base") if theme else None, DEFAULT_FONT_SIZE_PT)
    style.font.size = Pt(base_pt)
    text_hex = resolve_color_hex("theme.text", theme, "1F1F1F")
    if text_hex:
        style.font.color.rgb = RGBColor.from_string(text_hex)


def _apply_page(doc: Document, page) -> None:
    section = doc.sections[0]
    size = getattr(page, "size", "letter") if page else "letter"
    orientation = getattr(page, "orientation", "portrait") if page else "portrait"
    w_in, h_in = _PAGE_SIZES_IN.get(size, _PAGE_SIZES_IN["letter"])
    if orientation == "landscape":
        section.orientation = WD_ORIENT.LANDSCAPE
        w_in, h_in = h_in, w_in
    section.page_width = Inches(w_in)
    section.page_height = Inches(h_in)
    margins = getattr(page, "margins", None) if page else None
    if margins:
        m = margins.model_dump()
        if m.get("top") is not None:
            section.top_margin = Inches(length_to_inches(m["top"], 1.0))
        if m.get("bottom") is not None:
            section.bottom_margin = Inches(length_to_inches(m["bottom"], 1.0))
        if m.get("left") is not None:
            section.left_margin = Inches(length_to_inches(m["left"], 1.0))
        if m.get("right") is not None:
            section.right_margin = Inches(length_to_inches(m["right"], 1.0))


# ── rich text ────────────────────────────────────────────────────────────────

def _iter_spans(text):
    """Normalize RichText (str | list[InlineSpan]) into a list of span dicts."""
    if isinstance(text, str):
        return [{"type": "text", "text": text}]
    out = []
    for span in text:
        out.append(span.model_dump() if hasattr(span, "model_dump") else span)
    return out


def _apply_run_style(run, style: dict | None, theme: dict | None) -> None:
    if not style:
        return
    if style.get("bold") is not None:
        run.bold = style["bold"]
    if style.get("italic") is not None:
        run.italic = style["italic"]
    if style.get("underline") is not None:
        run.underline = style["underline"]
    if style.get("strikethrough"):
        run.font.strike = True
    if style.get("font_family"):
        run.font.name = style["font_family"]
    if style.get("font_size") is not None:
        run.font.size = Pt(length_to_pt(style["font_size"], DEFAULT_FONT_SIZE_PT))
    color = resolve_color_hex(style.get("color"), theme)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def _add_runs(paragraph, text, theme: dict | None, base_style: dict | None = None) -> None:
    for span in _iter_spans(text):
        stype = span.get("type", "text")
        if stype == "break":
            paragraph.add_run().add_break()
            continue
        run = paragraph.add_run(span.get("text", ""))
        if stype == "code":
            run.font.name = "Consolas"
        merged = {**(base_style or {}), **(span.get("style") or {})}
        _apply_run_style(run, merged, theme)
        if stype == "link" and span.get("href"):
            # python-docx has no first-class hyperlink; style it like one.
            run.font.underline = True
            link_hex = resolve_color_hex("theme.info", theme, "2F80ED")
            if link_hex:
                run.font.color.rgb = RGBColor.from_string(link_hex)


def _apply_para_style(paragraph, style: dict | None) -> None:
    if not style:
        return
    if style.get("align") in _ALIGN_MAP:
        paragraph.alignment = _ALIGN_MAP[style["align"]]
    pf = paragraph.paragraph_format
    if style.get("line_spacing") is not None:
        pf.line_spacing = style["line_spacing"]
    if style.get("space_before") is not None:
        pf.space_before = Pt(length_to_pt(style["space_before"], 0))
    if style.get("space_after") is not None:
        pf.space_after = Pt(length_to_pt(style["space_after"], 0))


def _shade(element, hex_color: str) -> None:
    """Apply background shading to a paragraph or table cell via OXML."""
    shd = element.makeelement(qn("w:shd"), {qn("w:fill"): hex_color, qn("w:val"): "clear"})
    element.append(shd)


# ── block dispatch ─────────────────────────────────────────────────────────--

def _render_block(doc, block, theme: dict | None, files: dict) -> None:
    handler = _BLOCK_HANDLERS.get(block.type)
    if handler is None:
        doc.add_paragraph(f"[unsupported block: {block.type}]")
        return
    handler(doc, block, theme, files)


def _h_heading(doc, block, theme, files):
    para = doc.add_heading(level=block.level)
    para.clear()
    heading_style = {"font_family": theme_heading_font(theme)}
    _add_runs(para, block.text, theme, base_style=heading_style)
    _apply_para_style(para, block.style.model_dump() if block.style else None)


def _h_paragraph(doc, block, theme, files):
    para = doc.add_paragraph()
    style = block.style.model_dump() if block.style else None
    _add_runs(para, block.text, theme, base_style=style)
    _apply_para_style(para, style)


def _h_list(style_name):
    def handler(doc, block, theme, files):
        _render_items(doc, block.items, theme, style_name, level=0,
                      checklist=(block.type == "checklist"))
    return handler


def _render_items(doc, items, theme, style_name, level, checklist):
    for item in items:
        para = doc.add_paragraph(style=style_name)
        if level:
            para.paragraph_format.left_indent = Inches(0.25 * level)
        if checklist:
            box = "☑ " if item.checked else "☐ "
            para.add_run(box)
        _add_runs(para, item.text, theme, base_style=item.style.model_dump() if item.style else None)
        if item.children:
            _render_items(doc, item.children, theme, style_name, level + 1, checklist)


def _h_table(doc, block, theme, files):
    cols = block.columns
    n_cols = len(cols)
    table = doc.add_table(rows=1, cols=n_cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    header_style = block.header_style.model_dump() if block.header_style else {}
    header_fill = resolve_color_hex(header_style.get("background_color"), theme) or \
        resolve_color_hex("theme.primary", theme, "263248")
    header_text = header_style.copy()
    header_text.setdefault("bold", True)
    header_text.setdefault("color", "#FFFFFF")

    # Header row
    hdr = table.rows[0].cells
    for i, col in enumerate(cols):
        cell = hdr[i]
        if header_fill:
            _shade(cell._tc.get_or_add_tcPr(), header_fill)
        para = cell.paragraphs[0]
        label = col.label if col.label is not None else col.key
        _add_runs(para, label, theme, base_style=header_text)
        if col.align in _ALIGN_MAP:
            para.alignment = _ALIGN_MAP[col.align]

    row_style = block.row_style.model_dump() if block.row_style else None
    band_hex = resolve_color_hex(block.band_color, theme) or "F2F2F2"

    # Body rows
    for r, row in enumerate(block.rows):
        cells = table.add_row().cells
        banded = block.banded and (r % 2 == 1)
        for i, col in enumerate(cols):
            cell = cells[i]
            if banded:
                _shade(cell._tc.get_or_add_tcPr(), band_hex)
            value = row.get(col.key, "")
            para = cell.paragraphs[0]
            _add_runs(para, _coerce_cell(value), theme, base_style=row_style)
            if col.align in _ALIGN_MAP:
                para.alignment = _ALIGN_MAP[col.align]

    # Column widths
    for i, col in enumerate(cols):
        if col.width is not None:
            w = Inches(length_to_inches(col.width, 1.0))
            for row in table.rows:
                row.cells[i].width = w

    _apply_merges(table, block.merged_cells)


def _coerce_cell(value):
    if isinstance(value, list):
        return value  # InlineSpan list
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if value is None:
        return ""
    return str(value)


def _apply_merges(table, merges):
    if not merges:
        return
    for m in merges:
        try:
            start = table.cell(m.row, m.col)
            end = table.cell(m.row + m.row_span - 1, m.col + m.col_span - 1)
            start.merge(end)
        except (IndexError, ValueError):
            continue


def _h_callout(doc, block, theme, files):
    token = _VARIANT_TOKEN.get(block.variant, "info")
    accent = resolve_color_hex(f"theme.{token}", theme, "2F80ED")
    fill = _tint(accent, 0.88)
    if block.title is not None:
        para = doc.add_paragraph()
        _shade(para._p.get_or_add_pPr(), fill)
        _add_runs(para, block.title, theme, base_style={"bold": True, "color": f"theme.{token}"})
    for inner in block.body:
        _render_block(doc, inner, theme, files)


def _h_blockquote(doc, block, theme, files):
    para = doc.add_paragraph(style="Intense Quote")
    _add_runs(para, block.text, theme, base_style=block.style.model_dump() if block.style else None)
    if block.attribution:
        att = doc.add_paragraph()
        _add_runs(att, block.attribution, theme, base_style={"italic": True, "color": "theme.muted"})


def _h_code_block(doc, block, theme, files):
    para = doc.add_paragraph()
    _shade(para._p.get_or_add_pPr(), "F5F5F5")
    run = para.add_run(block.code)
    run.font.name = "Consolas"
    run.font.size = Pt(9.5)


def _h_divider(doc, block, theme, files):
    para = doc.add_paragraph()
    p = para._p.get_or_add_pPr()
    pbdr = p.makeelement(qn("w:pBdr"), {})
    bottom = p.makeelement(qn("w:bottom"), {
        qn("w:val"): "single", qn("w:sz"): "6", qn("w:space"): "1", qn("w:color"): "auto",
    })
    pbdr.append(bottom)
    p.append(pbdr)


def _h_page_break(doc, block, theme, files):
    doc.add_page_break()


def _h_image(doc, block, theme, files):
    data = _load_image_bytes(block, files)
    if data is None:
        doc.add_paragraph(f"[image unavailable: {block.vfs_path or block.url or 'inline'}]")
        return
    para = doc.add_paragraph()
    if block.align in _ALIGN_MAP:
        para.alignment = _ALIGN_MAP[block.align]
    run = para.add_run()
    kwargs = {}
    if block.width is not None:
        kwargs["width"] = Inches(length_to_inches(block.width, 3.0))
    try:
        run.add_picture(BytesIO(data), **kwargs)
    except Exception:
        doc.add_paragraph("[image could not be embedded]")
        return
    if block.caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_runs(cap, block.caption, theme, base_style={"italic": True, "color": "theme.muted", "font_size": "9pt"})


def _load_image_bytes(block, files) -> bytes | None:
    if block.vfs_path and block.vfs_path in files:
        fd = files[block.vfs_path]
        try:
            return base64.b64decode(fd["content"]) if fd.get("encoding") == "base64" else fd["content"].encode()
        except Exception:
            return None
    if block.data_url and "," in block.data_url:
        try:
            return base64.b64decode(block.data_url.split(",", 1)[1])
        except Exception:
            return None
    return None


def _h_signature_block(doc, block, theme, files):
    n = block.columns
    rows = (len(block.lines) + n - 1) // n
    table = doc.add_table(rows=rows, cols=n)
    table.allow_autofit = True
    for idx, line in enumerate(block.lines):
        r, c = divmod(idx, n)
        cell = table.cell(r, c)
        # Signature line
        sig = cell.paragraphs[0]
        sig.add_run("_" * 30)
        label = cell.add_paragraph()
        _add_runs(label, line.label, theme, base_style={"font_size": "9pt", "color": "theme.muted"})
        if line.name:
            nm = cell.add_paragraph()
            _add_runs(nm, line.name, theme, base_style={"bold": True})
        if line.role:
            rl = cell.add_paragraph()
            _add_runs(rl, line.role, theme, base_style={"font_size": "9pt", "color": "theme.muted"})


def _h_toc(doc, block, theme, files):
    doc.add_heading(block.title or "Contents", level=2)
    note = doc.add_paragraph()
    _add_runs(note, "(table of contents updates when opened in Word)", theme,
              base_style={"italic": True, "color": "theme.muted", "font_size": "9pt"})


def _h_columns(doc, block, theme, files):
    # v1 flattens columns to sequential blocks.
    for column in block.columns:
        for inner in column:
            _render_block(doc, inner, theme, files)


def _h_equation(doc, block, theme, files):
    para = doc.add_paragraph()
    run = para.add_run(block.latex)
    run.font.name = "Cambria Math"
    run.italic = True


def _h_chart(doc, block, theme, files):
    para = doc.add_paragraph()
    _add_runs(para, f"[chart: {block.chart_type}{' — ' + block.title if block.title else ''}]",
              theme, base_style={"italic": True, "color": "theme.muted"})


_BLOCK_HANDLERS = {
    "heading": _h_heading,
    "paragraph": _h_paragraph,
    "bullet_list": _h_list("List Bullet"),
    "numbered_list": _h_list("List Number"),
    "checklist": _h_list("List Bullet"),
    "table": _h_table,
    "callout": _h_callout,
    "blockquote": _h_blockquote,
    "code_block": _h_code_block,
    "divider": _h_divider,
    "page_break": _h_page_break,
    "image": _h_image,
    "signature_block": _h_signature_block,
    "toc": _h_toc,
    "columns": _h_columns,
    "equation": _h_equation,
    "chart": _h_chart,
}


def _tint(hex_color: str, factor: float) -> str:
    """Lighten a hex color toward white by `factor` (0..1)."""
    try:
        r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, IndexError):
        return "EEEEEE"
    r = int(r + (255 - r) * factor)
    g = int(g + (255 - g) * factor)
    b = int(b + (255 - b) * factor)
    return f"{r:02X}{g:02X}{b:02X}"
