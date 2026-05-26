"""Extract readable content from office/PDF documents.

Library imports (`docx`, `openpyxl`, `pptx`, `pypdf`) are lazy so the rest of
the filesystem middleware works even if a doc library is missing.
"""

from __future__ import annotations

import io
import json
from typing import Any, Literal

from src.middleware.filesystem_middleware.document_utils.formats import DocumentFormat

ParseOutput = Literal["markdown", "text", "json", "structure"]


def parse_document(
    data: bytes,
    fmt: DocumentFormat,
    *,
    output: ParseOutput = "markdown",
    sheet: str | None = None,
    max_rows: int | None = None,
) -> str:
    """Parse a document's bytes into markdown / plain text / JSON / structure.

    `output="structure"` is docx-only and returns the visual-design summary
    (theme palette, default + heading fonts/colors, page geometry, table
    fills) rather than the body text — use it to mirror a template's styling.
    """
    if fmt == "docx":
        return _parse_docx(data, output)
    if fmt == "xlsx":
        return _parse_xlsx(data, output, sheet, max_rows)
    if fmt == "pptx":
        return _parse_pptx(data, output)
    if fmt == "pdf":
        return _parse_pdf(data, output)
    msg = f"Unsupported format: {fmt}"
    raise ValueError(msg)


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    out.extend("| " + " | ".join(c for c in row) + " |" for row in rows)
    return "\n".join(out)


def _parse_docx(data: bytes, output: ParseOutput) -> str:
    if output == "structure":
        from src.middleware.filesystem_middleware.document_utils.docx_structure import (
            extract_docx_structure,
        )

        return json.dumps(extract_docx_structure(data), ensure_ascii=False, indent=2)

    from docx import Document

    doc = Document(io.BytesIO(data))
    blocks: list[dict[str, Any]] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style = (para.style.name or "").lower() if para.style else ""
        level = 0
        if style.startswith("heading"):
            digits = "".join(ch for ch in style if ch.isdigit())
            level = int(digits) if digits else 1
        blocks.append({"type": "heading", "level": level, "text": text} if level else {"type": "paragraph", "text": text})
    tables = []
    for table in doc.tables:
        rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        if rows:
            tables.append({"headers": rows[0], "rows": rows[1:]})

    if output == "json":
        return json.dumps({"paragraphs": blocks, "tables": tables}, ensure_ascii=False, indent=2)

    lines: list[str] = []
    for b in blocks:
        if b["type"] == "heading":
            lines.append(f"{'#' * min(b['level'], 6)} {b['text']}" if output == "markdown" else b["text"])
        else:
            lines.append(b["text"])
    for t in tables:
        lines.append("")
        if output == "markdown":
            lines.append(_md_table(t["headers"], t["rows"]))
        else:
            lines.append("\n".join("\t".join(r) for r in [t["headers"], *t["rows"]]))
    return "\n".join(lines).strip()


def _parse_xlsx(data: bytes, output: ParseOutput, sheet: str | None, max_rows: int | None) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    sheet_names = [sheet] if sheet else wb.sheetnames
    parsed: dict[str, list[list[Any]]] = {}
    for name in sheet_names:
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        rows: list[list[Any]] = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if max_rows is not None and i >= max_rows:
                break
            rows.append(["" if c is None else str(c) for c in row])
        parsed[name] = rows
    wb.close()

    if output == "json":
        return json.dumps(parsed, ensure_ascii=False, indent=2)

    out: list[str] = []
    for name, rows in parsed.items():
        out.append(f"## {name}" if output == "markdown" else f"[{name}]")
        if rows:
            out.append(_md_table(rows[0], rows[1:]) if output == "markdown" else
                       "\n".join("\t".join(r) for r in rows))
        out.append("")
    return "\n".join(out).strip()


def _parse_pptx(data: bytes, output: ParseOutput) -> str:
    from pptx import Presentation

    prs = Presentation(io.BytesIO(data))
    slides: list[dict[str, Any]] = []
    for idx, slide in enumerate(prs.slides, start=1):
        texts = [
            shape.text_frame.text.strip()
            for shape in slide.shapes
            if shape.has_text_frame and shape.text_frame.text.strip()
        ]
        slides.append({"slide": idx, "text": texts})

    if output == "json":
        return json.dumps({"slides": slides}, ensure_ascii=False, indent=2)

    out: list[str] = []
    for s in slides:
        out.append(f"## Slide {s['slide']}" if output == "markdown" else f"[Slide {s['slide']}]")
        out.extend(s["text"])
        out.append("")
    return "\n".join(out).strip()


def _parse_pdf(data: bytes, output: ParseOutput) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]

    if output == "json":
        return json.dumps({"pages": pages}, ensure_ascii=False, indent=2)

    out: list[str] = []
    for i, text in enumerate(pages, start=1):
        out.append(f"## Page {i}" if output == "markdown" else f"[Page {i}]")
        out.append(text)
        out.append("")
    return "\n".join(out).strip()
