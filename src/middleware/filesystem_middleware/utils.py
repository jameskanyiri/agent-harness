"""Helpers for the in-state virtual filesystem.

Pure functions over a `files` dict (`path -> FileData`). Algorithms adapted from
deepagents `backends/utils.py` and workpods `filesystem_middleware/utils.py`,
trimmed to the harness's needs and using stdlib `fnmatch` (no `wcmatch` dep).
"""

from __future__ import annotations

import base64
import fnmatch
import mimetypes
import os
from datetime import UTC, datetime
from typing import Literal

from src.middleware.filesystem_middleware.config import (
    LINE_NUMBER_WIDTH,
    MAX_LINE_LENGTH,
    NUM_CHARS_PER_TOKEN,
)
from src.middleware.filesystem_middleware.schema import FileData

EMPTY_CONTENT_WARNING = "System reminder: File exists but has empty contents"

GrepMode = Literal["files_with_matches", "content", "count"]


# ── FileData construction & state reducer ────────────────────────────────────

def create_file_data(content: str, *, encoding: str = "utf-8", mime_type: str | None = None) -> FileData:
    """Build a FileData with creation/modification timestamps."""
    now = datetime.now(UTC).isoformat()
    fd: FileData = {"content": content, "encoding": encoding, "created_at": now, "modified_at": now}
    if mime_type is not None:
        fd["mime_type"] = mime_type
    return fd


def update_file_data(prev: FileData, content: str) -> FileData:
    """Return a copy of `prev` with new content, preserving `created_at`."""
    fd: FileData = {"content": content, "encoding": prev.get("encoding", "utf-8")}
    if "created_at" in prev:
        fd["created_at"] = prev["created_at"]
    if "mime_type" in prev:
        fd["mime_type"] = prev["mime_type"]
    fd["modified_at"] = datetime.now(UTC).isoformat()
    return fd


def file_data_to_string(fd: FileData) -> str:
    """Return the file's content as a string (text files only)."""
    content = fd["content"]
    return "\n".join(content) if isinstance(content, list) else content


def file_data_reducer(
    left: dict[str, FileData] | None,
    right: dict[str, FileData | None],
) -> dict[str, FileData]:
    """Merge VFS updates; a `None` value in `right` deletes that path."""
    if left is None:
        return {k: v for k, v in right.items() if v is not None}
    result = {**left}
    for key, value in right.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = value
    return result


# ── Path helpers ─────────────────────────────────────────────────────────────

def is_absolute(path: str) -> bool:
    return path.startswith("/")


def normalize_dir(path: str | None) -> str:
    """Normalize a directory path to start with `/` and drop a trailing slash."""
    path = path or "/"
    norm = path if path.startswith("/") else "/" + path
    return norm if norm == "/" else norm.rstrip("/")


def sanitize_tool_call_id(tool_call_id: str) -> str:
    """Make a tool_call_id safe as a path segment."""
    return tool_call_id.replace(".", "_").replace("/", "_").replace("\\", "_")


# ── Read-only disk-backed mounts ─────────────────────────────────────────────
# Map a VFS prefix to a real on-disk directory so `read_file` can serve files
# straight from disk (e.g. the skills library) without copying them into state.
_DISK_MOUNTS: dict[str, str] = {}


def register_disk_mount(vfs_prefix: str, disk_root: str) -> None:
    """Register a read-only disk-backed mount: VFS `vfs_prefix` -> disk `disk_root`."""
    _DISK_MOUNTS[vfs_prefix.rstrip("/")] = os.path.abspath(disk_root)


def resolve_disk_path(vfs_path: str) -> str | None:
    """Map a VFS path under a registered mount to a real file path (no traversal)."""
    for prefix, root in _DISK_MOUNTS.items():
        if vfs_path == prefix or vfs_path.startswith(prefix + "/"):
            rel = vfs_path[len(prefix) :].lstrip("/")
            candidate = os.path.normpath(os.path.join(root, rel))
            if (candidate == root or candidate.startswith(root + os.sep)) and os.path.isfile(candidate):
                return candidate
    return None


def disk_file_data(vfs_path: str) -> FileData | None:
    """Read a registered disk-mounted file as FileData (utf-8 text or base64 binary)."""
    disk = resolve_disk_path(vfs_path)
    if disk is None:
        return None
    try:
        with open(disk, encoding="utf-8") as f:
            return create_file_data(f.read())
    except UnicodeDecodeError:
        with open(disk, "rb") as f:
            data = f.read()
        mime = mimetypes.guess_type(disk)[0] or "application/octet-stream"
        return create_file_data(base64.b64encode(data).decode("ascii"), encoding="base64", mime_type=mime)
    except OSError:
        return None


# ── Line-number formatting & pagination ──────────────────────────────────────

def format_with_line_numbers(content: str | list[str], start_line: int = 1) -> str:
    """Format content `cat -n` style, chunking lines longer than MAX_LINE_LENGTH."""
    if isinstance(content, str):
        lines = content.split("\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
    else:
        lines = content

    out: list[str] = []
    for i, line in enumerate(lines):
        n = i + start_line
        if len(line) <= MAX_LINE_LENGTH:
            out.append(f"{n:{LINE_NUMBER_WIDTH}d}\t{line}")
            continue
        chunks = (len(line) + MAX_LINE_LENGTH - 1) // MAX_LINE_LENGTH
        for c in range(chunks):
            chunk = line[c * MAX_LINE_LENGTH : (c + 1) * MAX_LINE_LENGTH]
            if c == 0:
                out.append(f"{n:{LINE_NUMBER_WIDTH}d}\t{chunk}")
            else:
                marker = f"{n}.{c}"
                out.append(f"{marker:>{LINE_NUMBER_WIDTH}}\t{chunk}")
    return "\n".join(out)


def paginate(content: str, offset: int, limit: int) -> str:
    """Line-numbered window of `content` with a footer when more lines remain."""
    if not content or not content.strip():
        return EMPTY_CONTENT_WARNING

    lines = content.splitlines()
    total = len(lines)
    selected = lines[offset : offset + limit]
    if not selected:
        return f"Error: offset {offset} is beyond end of file ({total} lines)"

    body = format_with_line_numbers(selected, start_line=offset + 1)
    if offset + limit < total:
        body += f"\n\n[Showing lines {offset + 1}-{offset + len(selected)} of {total}. Use offset/limit to read more.]"
    return body


def make_preview(content: str, *, head_lines: int = 5, tail_lines: int = 5) -> str:
    """Head+tail preview with a truncation marker (for offloaded/large content)."""
    lines = content.splitlines()
    if len(lines) <= head_lines + tail_lines:
        return format_with_line_numbers([ln[:1000] for ln in lines], start_line=1)
    head = format_with_line_numbers([ln[:1000] for ln in lines[:head_lines]], start_line=1)
    notice = f"\n... [{len(lines) - head_lines - tail_lines} lines truncated] ...\n"
    tail = format_with_line_numbers(
        [ln[:1000] for ln in lines[-tail_lines:]], start_line=len(lines) - tail_lines + 1
    )
    return head + notice + tail


def estimate_tokens(text: str) -> int:
    """Rough token estimate (no tokenizer): chars / NUM_CHARS_PER_TOKEN."""
    return len(text) // NUM_CHARS_PER_TOKEN


# Key used on a ToolMessage's `additional_kwargs` to mark that a path's content
# is now known to the agent (read or freshly written). `edit_file` requires it.
READ_TAG = "read_file_path"


def path_was_read(messages: list, file_path: str) -> bool:
    """True if a prior read_file/write_file in the conversation covered `file_path`.

    Reads are tagged on their ToolMessage via `additional_kwargs[READ_TAG]`. This
    scans the message history (which persists across turns), so the normal
    read-then-edit flow passes; a blind edit with no prior read does not.
    """
    for message in messages:
        ak = getattr(message, "additional_kwargs", None) or {}
        if ak.get(READ_TAG) == file_path:
            return True
    return False


# ── Multimodal block ─────────────────────────────────────────────────────────

def build_media_content_block(b64_data: str, mime_type: str, filename: str) -> dict:
    """A LangChain multimodal content block for a base64-encoded binary file.

    The `source_type: "base64"` shape is translated to the right provider-native
    form by the model wrapper. PDFs/Office docs flow through the `file` block;
    image/audio/video have dedicated types.
    """
    if mime_type.startswith("image/"):
        return {"type": "image", "source_type": "base64", "data": b64_data, "mime_type": mime_type}
    if mime_type.startswith("audio/"):
        return {"type": "audio", "source_type": "base64", "data": b64_data, "mime_type": mime_type}
    if mime_type.startswith("video/"):
        return {"type": "video", "source_type": "base64", "data": b64_data, "mime_type": mime_type}
    return {
        "type": "file",
        "source_type": "base64",
        "data": b64_data,
        "mime_type": mime_type,
        "filename": filename,
    }


# ── String replacement (edit_file) ───────────────────────────────────────────

def perform_string_replacement(
    content: str, old_string: str, new_string: str, replace_all: bool = False
) -> tuple[str, int] | str:
    """Replace `old_string` with validation. Returns (new_content, count) or an error string."""
    occurrences = content.count(old_string)
    if occurrences == 0:
        return f"Error: String not found in file: '{old_string}'"
    if occurrences > 1 and not replace_all:
        return (
            f"Error: String '{old_string}' appears {occurrences} times. Use replace_all=True "
            "to replace all, or provide a more specific string with surrounding context."
        )
    return content.replace(old_string, new_string), occurrences


# ── Directory / glob / grep over the files dict ──────────────────────────────

def _relative(path: str, base: str) -> str:
    if base == "/":
        return path[1:]
    return path[len(base) + 1 :] if path.startswith(base + "/") else path


def list_dir(files: dict[str, FileData], path: str = "/") -> list[str]:
    """Immediate children of `path`: file paths, and subdirs with a trailing `/`."""
    base = normalize_dir(path)
    prefix = "/" if base == "/" else base + "/"
    entries: set[str] = set()
    for fp in files:
        if not fp.startswith(prefix):
            continue
        rest = fp[len(prefix) :]
        if "/" in rest:
            entries.add(prefix + rest.split("/", 1)[0] + "/")
        else:
            entries.add(fp)
    return sorted(entries)


def glob_paths(files: dict[str, FileData], pattern: str, path: str = "/") -> list[str]:
    """Paths under `path` matching `pattern` (fnmatch), newest first.

    Uses stdlib fnmatch on the path relative to `path`; `*` matches across `/`,
    which is intentionally permissive for a flat in-state VFS.
    """
    base = normalize_dir(path)
    prefix = "/" if base == "/" else base + "/"
    pat = pattern.lstrip("/")
    matched: list[tuple[str, str]] = []
    for fp, fd in files.items():
        if base != "/" and not fp.startswith(prefix):
            continue
        rel = _relative(fp, base)
        if fnmatch.fnmatch(rel, pat):
            matched.append((fp, fd.get("modified_at", "")))
    matched.sort(key=lambda x: x[1], reverse=True)
    return [fp for fp, _ in matched]


def grep_files(
    files: dict[str, FileData],
    pattern: str,
    path: str | None = None,
    glob: str | None = None,
    output_mode: GrepMode = "files_with_matches",
) -> str:
    """Literal (non-regex) substring search across text files in the VFS."""
    base = normalize_dir(path)
    prefix = "/" if base == "/" else base + "/"
    results: dict[str, list[tuple[int, str]]] = {}
    for fp, fd in files.items():
        if base != "/" and not (fp == base or fp.startswith(prefix)):
            continue
        if glob and not fnmatch.fnmatch(os.path.basename(fp), glob):
            continue
        if fd.get("encoding", "utf-8") != "utf-8":
            continue
        for i, line in enumerate(file_data_to_string(fd).split("\n"), start=1):
            if pattern in line:
                results.setdefault(fp, []).append((i, line))

    if not results:
        return "No matches found"
    if output_mode == "files_with_matches":
        return "\n".join(sorted(results))
    if output_mode == "count":
        return "\n".join(f"{fp}: {len(m)}" for fp, m in sorted(results.items()))
    lines: list[str] = []
    for fp in sorted(results):
        lines.append(f"{fp}:")
        lines.extend(f"  {n}: {ln}" for n, ln in results[fp])
    return "\n".join(lines)
