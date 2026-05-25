"""Artifact lifecycle over the in-state VFS.

An artifact lives under `/artifacts/{id}/`:
- `artifact.json`        — the current, validated spec (canonical, indent-2 JSON).
- `versions/v{N}.json`   — an immutable snapshot of each saved state (v1 = first save).
- `exports/{file_name}`  — the rendered `.docx`/`.xlsx` (base64), written by render_artifact.

The agent addresses a *new* artifact with the sentinel path `/artifacts/new/artifact.json`
(write_file mints an id and rewrites the path); thereafter it edits
`/artifacts/{id}/artifact.json`. "current version" = highest snapshot present, so the
stale-edit guard just compares the caller's expected version to that. Mirrors splotch's
artifact reuse of the filesystem tools.
"""

from __future__ import annotations

import json
import re
import secrets
from dataclasses import dataclass, field

from .validation import parse_and_validate

ARTIFACTS_PREFIX = "/artifacts"
NEW_SENTINEL = "/artifacts/new/artifact.json"

_SPEC_PATH_RE = re.compile(r"^/artifacts/(art_[a-z0-9]{10})/artifact\.json$")
_VERSION_RE = re.compile(r"^/artifacts/(art_[a-z0-9]{10})/versions/v(\d+)\.json$")


# ── path helpers ──────────────────────────────────────────────────────────────

def mint_id() -> str:
    return "art_" + secrets.token_hex(5)  # 10 hex chars


def spec_path(artifact_id: str) -> str:
    return f"{ARTIFACTS_PREFIX}/{artifact_id}/artifact.json"


def version_path(artifact_id: str, n: int) -> str:
    return f"{ARTIFACTS_PREFIX}/{artifact_id}/versions/v{n}.json"


def export_path(artifact_id: str, file_name: str) -> str:
    return f"{ARTIFACTS_PREFIX}/{artifact_id}/exports/{file_name}"


def is_new_sentinel(path: str) -> bool:
    return path == NEW_SENTINEL


def artifact_id_from_spec_path(path: str) -> str | None:
    m = _SPEC_PATH_RE.match(path)
    return m.group(1) if m else None


def is_artifact_spec_path(path: str) -> bool:
    """True for the new-sentinel or any existing `/artifacts/{id}/artifact.json`."""
    return is_new_sentinel(path) or artifact_id_from_spec_path(path) is not None


def current_version(files: dict, artifact_id: str) -> int:
    """Highest version snapshot present for this artifact (0 if none)."""
    highest = 0
    for path in files:
        m = _VERSION_RE.match(path)
        if m and m.group(1) == artifact_id:
            highest = max(highest, int(m.group(2)))
    return highest


# ── result type ───────────────────────────────────────────────────────────────

@dataclass
class LifecycleResult:
    ok: bool
    artifact_id: str | None = None
    version: int | None = None
    files_update: dict = field(default_factory=dict)
    message: str = ""
    error: str | None = None


def _canonical(content: str) -> str:
    """Re-serialize the validated JSON with stable indent-2 formatting, so what the
    agent reads back is predictable to edit."""
    return json.dumps(json.loads(content), indent=2, ensure_ascii=False)


# ── operations ─────────────────────────────────────────────────────────────────

def apply_save(files: dict, path: str, content: str) -> LifecycleResult:
    """Validate + persist a spec written to an artifact path.

    - new sentinel  → mint an id, write artifact.json + versions/v1.json (version 1).
    - existing spec → snapshot the new state to versions/v{N+1}.json and overwrite
      artifact.json (version N+1).
    Returns the `files` updates to merge plus the id/version, or an error."""
    result = parse_and_validate(content)
    if not result.ok:
        return LifecycleResult(
            ok=False,
            error="Artifact spec is invalid — fix these and write again:\n"
            + result.render_errors(),
        )

    canonical = _canonical(content)

    if is_new_sentinel(path):
        artifact_id = mint_id()
        version = 1
    else:
        artifact_id = artifact_id_from_spec_path(path)
        if artifact_id is None:
            return LifecycleResult(ok=False, error=f"Not an artifact spec path: {path}")
        version = current_version(files, artifact_id) + 1

    files_update = {
        spec_path(artifact_id): _file(canonical),
        version_path(artifact_id, version): _file(canonical),
    }
    warn = ("\nWarnings:\n" + "\n".join(f"- {w}" for w in result.warnings)) if result.warnings else ""
    return LifecycleResult(
        ok=True,
        artifact_id=artifact_id,
        version=version,
        files_update=files_update,
        message=(
            f"Saved artifact {artifact_id} (version {version}) to {spec_path(artifact_id)}.\n"
            f"Render it with render_artifact when ready." + warn
        ),
    )


def check_stale(files: dict, artifact_id: str, expected_version: int | None) -> str | None:
    """Return an error string if `expected_version` doesn't match the live version."""
    if expected_version is None:
        return None
    live = current_version(files, artifact_id)
    if expected_version != live:
        return (
            f"Stale edit: you targeted version {expected_version} of {artifact_id}, "
            f"but the current version is {live}. Read {spec_path(artifact_id)} again "
            f"and retry against the latest."
        )
    return None


def revalidate(content: str) -> str | None:
    """After an edit, confirm the spec still validates. Returns an error string or None."""
    result = parse_and_validate(content)
    if result.ok:
        return None
    return "Edit produced an invalid spec — the change was not applied:\n" + result.render_errors()


def snapshot_after_edit(files: dict, artifact_id: str, new_content: str) -> dict:
    """Files update for an edit: bump version with a fresh snapshot + overwrite spec."""
    canonical = _canonical(new_content)
    version = current_version(files, artifact_id) + 1
    return {
        spec_path(artifact_id): _file(canonical),
        version_path(artifact_id, version): _file(canonical),
    }


def _file(content: str) -> dict:
    # Local import keeps this module importable without the middleware package loaded.
    from src.middleware.filesystem_middleware.utils import create_file_data

    return create_file_data(content)
