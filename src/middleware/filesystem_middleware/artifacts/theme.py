"""Theme resolution: palette tokens and length parsing.

Shared by the document and spreadsheet renderers. Mirrors splotch's theme.ts /
util.ts: `theme.<token>` color refs resolve against a default palette (overridden
by the spec's `color_palette`), and CSS-ish lengths convert to points.
"""

from __future__ import annotations

import re

DEFAULT_FONT_FAMILY = "Aptos"
DEFAULT_HEADING_FONT = "Aptos Display"
DEFAULT_FONT_SIZE_PT = 11.0

# Default palette; a spec's theme.color_palette overrides individual keys.
DEFAULT_PALETTE: dict[str, str] = {
    "primary": "#263248",
    "accent": "#D8C3AE",
    "neutral": "#7C7C7C",
    "text": "#1F1F1F",
    "bg": "#FFFFFF",
    "muted": "#999999",
    "success": "#1F8A4C",
    "warning": "#D4A017",
    "danger": "#C0392B",
    "info": "#2F80ED",
}

_LENGTH_RE = re.compile(r"^(-?\d+(?:\.\d+)?)(in|cm|mm|pt|px|em|%)?$")


def palette_from_theme(theme: dict | None) -> dict[str, str]:
    """Merge a spec theme's color_palette over the defaults."""
    out = dict(DEFAULT_PALETTE)
    if theme and isinstance(theme.get("color_palette"), dict):
        for k, v in theme["color_palette"].items():
            if isinstance(v, str):
                out[k] = _strip_token(v) or v
    return out


def _strip_token(value: str) -> str | None:
    """A palette value may itself be a token; resolve one level against defaults."""
    if value.startswith("theme."):
        return DEFAULT_PALETTE.get(value[len("theme.") :])
    return value


def normalize_hex(value: str) -> str:
    """Return a 6-hex string without '#', as python-docx/openpyxl want (RRGGBB)."""
    v = value.lstrip("#")
    return v[:6].upper() if len(v) >= 6 else v.upper()


def resolve_color_hex(value: str | None, theme: dict | None, fallback: str | None = None) -> str | None:
    """Resolve a ColorRef ('#RRGGBB' or 'theme.<token>') to a bare hex string."""
    if not value:
        return fallback
    if value.startswith("theme."):
        key = value[len("theme.") :]
        resolved = palette_from_theme(theme).get(key)
        return normalize_hex(resolved) if resolved else fallback
    return normalize_hex(value)


def length_to_pt(length: object, fallback_pt: float = DEFAULT_FONT_SIZE_PT) -> float:
    """Convert a Length (number or '12pt'/'1in'/'2cm'/'10px'/'1em') to points."""
    if isinstance(length, (int, float)):
        return float(length)
    if not isinstance(length, str):
        return fallback_pt
    m = _LENGTH_RE.match(length.strip())
    if not m:
        return fallback_pt
    value = float(m.group(1))
    unit = m.group(2) or "pt"
    return {
        "in": value * 72,
        "cm": (value / 2.54) * 72,
        "mm": (value / 25.4) * 72,
        "pt": value,
        "px": value * 0.75,
        "em": value * 12,
        "%": fallback_pt,  # percent has no absolute meaning here
    }.get(unit, fallback_pt)


def length_to_inches(length: object, fallback_in: float) -> float:
    """Convert a Length to inches (for python-docx margins/widths)."""
    return length_to_pt(length, fallback_in * 72) / 72


def theme_font(theme: dict | None) -> str:
    if theme and theme.get("font_family"):
        return theme["font_family"]
    return DEFAULT_FONT_FAMILY


def theme_heading_font(theme: dict | None) -> str:
    if theme and theme.get("font_family_heading"):
        return theme["font_family_heading"]
    if theme and theme.get("font_family"):
        return theme["font_family"]
    return DEFAULT_HEADING_FONT
