"""Parse + validate artifact specs, with friendly error messages.

A bad spec is rejected with field-path errors and "did you mean X" hints (alias map
+ closest-match against the allowed fields at that location), so the agent can fix the
JSON without guessing. Mirrors splotch's validate.ts.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field

from pydantic import TypeAdapter, ValidationError

from .schema import ArtifactSpec

_ADAPTER = TypeAdapter(ArtifactSpec)

# Common wrong-name -> right-name aliases (checked before fuzzy matching).
ALIAS_HINTS: dict[str, str] = {
    "font": "font_family",
    "fontfamily": "font_family",
    "typeface": "font_family",
    "size": "font_size",
    "fontsize": "font_size",
    "fill": "background_color",
    "bg": "background_color",
    "background": "background_color",
    "colour": "color",
    "text_color": "color",
    "textcolor": "color",
    "bgcolor": "background_color",
    "strike": "strikethrough",
    "alignment": "align",
    "valignment": "valign",
    "weight": "bold",
    "rows_data": "rows",
    "header": "header_style",
    "number_fmt": "number_format",
    "numformat": "number_format",
    "freeze_panes": "freeze",
    "frozen": "freeze",
    "palette": "color_palette",
    "colors": "color_palette",
    "heading_font": "font_family_heading",
    "content": "body",
    "blocks": "body",
    "filename": "file_name",
    "name": "file_name",  # only at envelope level; harmless as a generic hint
}


@dataclass
class SpecError:
    path: str
    message: str
    hint: str | None = None

    def render(self) -> str:
        loc = self.path or "(root)"
        line = f"- {loc}: {self.message}"
        if self.hint:
            line += f"  → {self.hint}"
        return line


@dataclass
class ValidationResult:
    ok: bool
    spec: object | None = None  # the validated DocumentSpec/SpreadsheetSpec
    errors: list[SpecError] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def render_errors(self) -> str:
        return "\n".join(e.render() for e in self.errors)


def _loc_to_path(loc: tuple) -> str:
    """Turn a pydantic error loc tuple into a dotted/bracketed JSON path."""
    parts: list[str] = []
    for item in loc:
        if isinstance(item, int):
            parts.append(f"[{item}]")
        else:
            parts.append(("." if parts else "") + str(item))
    return "".join(parts).lstrip(".")


def _hint_for(field_name: str, allowed: list[str]) -> str | None:
    if not field_name:
        return None
    key = field_name.lower().replace("-", "_")
    if key in ALIAS_HINTS and ALIAS_HINTS[key] in allowed:
        return f"did you mean '{ALIAS_HINTS[key]}'?"
    close = difflib.get_close_matches(field_name, allowed, n=1, cutoff=0.6)
    if close:
        return f"did you mean '{close[0]}'?"
    if allowed:
        shown = ", ".join(sorted(allowed)[:12])
        return f"allowed fields: {shown}"
    return None


def _allowed_fields(err: dict) -> list[str]:
    """Best-effort: pydantic puts the offending input under err['input']; the
    expected fields for 'extra_forbidden' are not in the error, so we fall back to
    the union of known field names across our models."""
    return _ALL_FIELD_NAMES


def _format_error(err: dict) -> SpecError:
    loc = err.get("loc", ())
    path = _loc_to_path(loc)
    etype = err.get("type", "")
    msg = err.get("msg", "invalid value")

    if etype == "extra_forbidden":
        bad = str(loc[-1]) if loc else ""
        hint = _hint_for(bad, _allowed_fields(err))
        return SpecError(path=path, message=f"unexpected field '{bad}'", hint=hint)

    if etype == "missing":
        return SpecError(path=path, message="required field is missing")

    if etype in ("union_tag_invalid", "union_tag_not_found"):
        return SpecError(
            path=path,
            message=msg,
            hint="check the 'type'/'artifact_type' discriminator value",
        )

    return SpecError(path=path, message=msg)


def parse_and_validate(content: str) -> ValidationResult:
    """JSON -> validated ArtifactSpec, or a ValidationResult full of friendly errors."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        return ValidationResult(
            ok=False,
            errors=[SpecError(path="(json)", message=f"invalid JSON: {e.msg} at line {e.lineno} col {e.colno}")],
        )

    if not isinstance(data, dict):
        return ValidationResult(
            ok=False,
            errors=[SpecError(path="(root)", message="spec must be a JSON object")],
        )

    try:
        spec = _ADAPTER.validate_python(data)
    except ValidationError as e:
        errors = [_format_error(err) for err in e.errors()]
        return ValidationResult(ok=False, errors=errors)

    warnings = _cross_checks(spec)
    return ValidationResult(ok=True, spec=spec, warnings=warnings)


def _cross_checks(spec: object) -> list[str]:
    """Non-fatal sanity checks that pydantic can't express structurally."""
    warnings: list[str] = []

    major = str(getattr(spec, "schema_version", "1.0")).split(".")[0]
    if major != "1":
        warnings.append(
            f"schema_version {getattr(spec, 'schema_version', '?')!r} has major != 1; "
            "rendering may be incomplete"
        )

    if getattr(spec, "artifact_type", None) == "spreadsheet":
        for sheet in getattr(spec, "sheets", []):
            if sheet.columns and sheet.rows:
                keys = {c.key for c in sheet.columns}
                for i, row in enumerate(sheet.rows):
                    extra = set(row.keys()) - keys
                    if extra:
                        warnings.append(
                            f"sheet {sheet.name!r} row {i}: keys {sorted(extra)} are not "
                            f"declared columns (declared: {sorted(keys)})"
                        )
                        break  # one warning per sheet is enough
    return warnings


def _collect_field_names() -> list[str]:
    """Union of declared field names across every artifact model, for hint fallback."""
    import inspect

    from pydantic import BaseModel

    from . import schema as _schema

    names: set[str] = set()
    for _, obj in inspect.getmembers(_schema):
        if inspect.isclass(obj) and issubclass(obj, BaseModel) and obj is not BaseModel:
            names.update(obj.model_fields.keys())
    return sorted(names)


_ALL_FIELD_NAMES = _collect_field_names()
