from typing import NotRequired, TypedDict


class FileData(TypedDict):
    """A single file stored in the in-state virtual filesystem."""

    content: str
    """File content as a plain string: UTF-8 text, or base64-encoded binary."""

    encoding: str
    """Content encoding: `"utf-8"` for text, `"base64"` for binary."""

    created_at: NotRequired[str]
    """ISO 8601 timestamp of file creation."""

    modified_at: NotRequired[str]
    """ISO 8601 timestamp of last modification."""

    mime_type: NotRequired[str]
    """MIME type, set for binary files (images, PDFs, generated documents)."""
