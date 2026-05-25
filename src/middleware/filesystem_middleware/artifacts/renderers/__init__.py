"""Render a validated artifact spec to file bytes.

`render_artifact` dispatches on `artifact_type` to the document/spreadsheet renderer
and returns the bytes plus the mime type and extension the caller stores in the VFS.
"""

from __future__ import annotations

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def render_artifact(spec: object, files: dict | None = None) -> tuple[bytes, str, str]:
    """Return (bytes, mime, ext) for a validated DocumentSpec/SpreadsheetSpec.

    `files` is the in-state VFS, used to resolve `vfs_path` image references.
    """
    artifact_type = getattr(spec, "artifact_type", None)
    if artifact_type == "document":
        from .document import render_document

        return render_document(spec, files or {}), DOCX_MIME, "docx"
    if artifact_type == "spreadsheet":
        from .spreadsheet import render_spreadsheet

        return render_spreadsheet(spec, files or {}), XLSX_MIME, "xlsx"
    raise ValueError(f"cannot render unknown artifact_type {artifact_type!r}")
