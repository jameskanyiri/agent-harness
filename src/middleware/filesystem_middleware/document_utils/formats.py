"""Document format detection (pdf / docx / xlsx / pptx)."""

import mimetypes
import os
from typing import Literal

DocumentFormat = Literal["pdf", "docx", "xlsx", "pptx"]

FORMAT_MIME_TYPES: dict[DocumentFormat, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

_MIME_TO_FORMAT: dict[str, DocumentFormat] = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.ms-excel": "xlsx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
}

_EXT_TO_FORMAT: dict[str, DocumentFormat] = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".xlsx": "xlsx",
    ".xlsm": "xlsx",
    ".pptx": "pptx",
}


def normalize_format(value: str | None) -> DocumentFormat | None:
    if not value:
        return None
    cleaned = value.lower().strip().lstrip(".")
    return cleaned if cleaned in FORMAT_MIME_TYPES else None  # type: ignore[return-value]


def infer_format(
    *, file_path: str, mime_type: str | None = None, format_hint: str | None = None
) -> DocumentFormat | None:
    """Resolve the document format from an explicit hint, mime type, or extension."""
    hinted = normalize_format(format_hint)
    if hinted:
        return hinted
    if mime_type:
        normalized = mime_type.lower().split(";")[0].strip()
        if normalized in _MIME_TO_FORMAT:
            return _MIME_TO_FORMAT[normalized]
    ext = os.path.splitext(file_path.lower())[1]
    if ext in _EXT_TO_FORMAT:
        return _EXT_TO_FORMAT[ext]
    guessed, _ = mimetypes.guess_type(file_path)
    return _MIME_TO_FORMAT.get(guessed.lower()) if guessed else None


def mime_type_for_format(fmt: DocumentFormat) -> str:
    return FORMAT_MIME_TYPES[fmt]
