"""Generate office/PDF documents from content or structured input.

Library imports (`docx`, `openpyxl`, `pptx`, `reportlab`) are lazy. Markdown
handling is intentionally simple: headings (`#`), bullets (`- `), and pipe
tables are recognized; everything else is a paragraph.
"""

from __future__ import annotations

import io
from typing import Any

from src.middleware.filesystem_middleware.document_utils.formats import DocumentFormat


def generate_document(
    fmt: DocumentFormat,
    *,
    content: str | None = None,
    title: str | None = None,
    tables: list[dict[str, Any]] | None = None,
    sheets: list[dict[str, Any]] | None = None,
    slides: list[dict[str, Any]] | None = None,
) -> bytes:
    """Generate document bytes for `fmt` from markdown content / structured input."""
    if fmt == "docx":
        return _generate_docx(content, title, tables)
    if fmt == "xlsx":
        return _generate_xlsx(sheets, tables)
    if fmt == "pptx":
        return _generate_pptx(content, title, slides)
    if fmt == "pdf":
        return _generate_pdf(content, title)
    msg = f"Unsupported format: {fmt}"
    raise ValueError(msg)


def _split_md_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    cells = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]
    headers = cells[0]
    rows = [r for r in cells[2:]] if len(cells) > 1 else []  # skip the `---` separator row
    return headers, rows


def _generate_docx(content: str | None, title: str | None, tables: list[dict[str, Any]] | None) -> bytes:
    from docx import Document

    doc = Document()
    if title:
        doc.add_heading(title, level=0)

    lines = (content or "").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            doc.add_heading(stripped.lstrip("#").strip(), level=min(level, 9))
        elif stripped.startswith(("- ", "* ")):
            doc.add_paragraph(stripped[2:].strip(), style="List Bullet")
        elif stripped.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].strip()) <= set("|-: "):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            headers, rows = _split_md_table(block)
            table = doc.add_table(rows=1, cols=len(headers))
            for c, h in enumerate(headers):
                table.rows[0].cells[c].text = h
            for row in rows:
                cells = table.add_row().cells
                for c, val in enumerate(row[: len(headers)]):
                    cells[c].text = val
            continue
        else:
            doc.add_paragraph(stripped)
        i += 1

    for t in tables or []:
        headers = t.get("headers", [])
        table = doc.add_table(rows=1, cols=len(headers))
        for c, h in enumerate(headers):
            table.rows[0].cells[c].text = str(h)
        for row in t.get("rows", []):
            cells = table.add_row().cells
            for c, val in enumerate(row[: len(headers)]):
                cells[c].text = str(val)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _generate_xlsx(sheets: list[dict[str, Any]] | None, tables: list[dict[str, Any]] | None) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    wb.remove(wb.active)

    # `sheets`: [{"name": str, "rows": [[...], ...]}]; `tables` fall onto a default sheet.
    sources = list(sheets or [])
    if not sources and tables:
        rows: list[list[Any]] = []
        for t in tables:
            if t.get("headers"):
                rows.append(t["headers"])
            rows.extend(t.get("rows", []))
        sources = [{"name": "Sheet1", "rows": rows}]
    if not sources:
        sources = [{"name": "Sheet1", "rows": []}]

    for spec in sources:
        ws = wb.create_sheet(title=str(spec.get("name", "Sheet"))[:31])
        for row in spec.get("rows", []):
            ws.append(list(row))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _generate_pptx(content: str | None, title: str | None, slides: list[dict[str, Any]] | None) -> bytes:
    from pptx import Presentation

    prs = Presentation()
    specs = list(slides or [])
    # If no structured slides, make one slide from title + content.
    if not specs:
        specs = [{"title": title or "Slide", "bullets": [ln.strip("- ").strip() for ln in (content or "").split("\n") if ln.strip()]}]

    for spec in specs:
        layout = prs.slide_layouts[1]  # Title + Content
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = str(spec.get("title", ""))
        bullets = spec.get("bullets")
        body_text = spec.get("content")
        tf = slide.placeholders[1].text_frame
        if bullets:
            tf.text = str(bullets[0]) if bullets else ""
            for b in bullets[1:]:
                tf.add_paragraph().text = str(b)
        elif body_text:
            tf.text = str(body_text)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def _generate_pdf(content: str | None, title: str | None) -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter)
    styles = getSampleStyleSheet()
    flow = []
    if title:
        flow.append(Paragraph(title, styles["Title"]))
        flow.append(Spacer(1, 12))
    for line in (content or "").split("\n"):
        stripped = line.strip()
        if not stripped:
            flow.append(Spacer(1, 8))
            continue
        if stripped.startswith("#"):
            text = stripped.lstrip("#").strip()
            level = min(len(stripped) - len(stripped.lstrip("#")), 3)
            flow.append(Paragraph(text, styles[f"Heading{level}"]))
        else:
            flow.append(Paragraph(stripped, styles["BodyText"]))
    doc.build(flow)
    return buf.getvalue()
