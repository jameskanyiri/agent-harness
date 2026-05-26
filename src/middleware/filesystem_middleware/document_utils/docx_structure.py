"""Visual-design extractor for `.docx` files.

`_parse_docx` (via python-docx) only pulls text + structure. This module
fills the styling gap an agent needs to answer "what does this document look
like" and "rebuild me one just like this": the theme palette, default and
heading fonts/colors/sizes, page geometry, and table fills.

It is a faithful port of the splotch-agent TS implementation
(`workers/splotch-agent/.../document_utils/docxStructure.ts`) — pure
`zipfile` + regex over the three OOXML parts, no extra dependencies:

  - `word/theme/theme1.xml`  → the 12 theme color slots
  - `word/styles.xml`        → doc defaults + Heading1..9 + named run styles
  - `word/document.xml`      → page geometry, table fills, image count
"""

from __future__ import annotations

import io
import re
import zipfile
from typing import Any

THEME_PATH = "word/theme/theme1.xml"
STYLES_PATH = "word/styles.xml"
DOCUMENT_PATH = "word/document.xml"

DXA_PER_INCH = 1440

# Always surface these named paragraph styles when present.
_KEEP_NAMED_STYLES = ("Title", "Subtitle", "Quote", "IntenseQuote")

# Built-in noise to drop from `namedStyles`: the `*Char` run companions of
# paragraph styles, and Word's stock table/list gallery (LightShading,
# MediumGrid2, ColorfulList, …, with optional `-AccentN`). These aren't body
# text styling and would otherwise flood the output (~120 entries) and bury
# the theme + heading signal a template-mirror actually needs.
_NOISE_STYLE_RE = re.compile(
    r"Char$"
    r"|^(?:Light(?:Shading|List|Grid)"
    r"|Medium(?:Shading|List)[12]|MediumGrid[23]"
    r"|DarkList|Colorful(?:Shading|List|Grid))(?:-Accent[1-6])?$"
)

# Theme color slot -> its OOXML tag name inside <a:clrScheme>.
_THEME_SLOTS: list[tuple[str, str]] = [
    ("dark1", "dk1"),
    ("light1", "lt1"),
    ("dark2", "dk2"),
    ("light2", "lt2"),
    ("accent1", "accent1"),
    ("accent2", "accent2"),
    ("accent3", "accent3"),
    ("accent4", "accent4"),
    ("accent5", "accent5"),
    ("accent6", "accent6"),
    ("hyperlink", "hlink"),
    ("followedHyperlink", "folHlink"),
]


# --------------------------------------------------------------------------
# Unit + value helpers
# --------------------------------------------------------------------------


def _normalize_hex(hex_str: str) -> str:
    """Uppercase, drop a leading `#`, and strip the alpha from 8-digit hex."""
    trimmed = hex_str.upper().lstrip("#")
    if len(trimmed) == 8:  # AARRGGBB -> RRGGBB
        return trimmed[2:]
    return trimmed


def _dxa_to_inches(dxa: int) -> float:
    return round(dxa / DXA_PER_INCH, 3)


def _half_point_to_pt(half_point: int) -> float | int:
    pt = half_point / 2
    return int(pt) if float(pt).is_integer() else pt


# --------------------------------------------------------------------------
# Run-property extractors (operate on an <w:rPr> fragment)
# --------------------------------------------------------------------------


def _extract_font_name(xml: str) -> str | None:
    m = re.search(r'<w:rFonts\b[^>]*\bw:ascii\s*=\s*"([^"]+)"', xml)
    if m:
        return m.group(1)
    m = re.search(r'<w:rFonts\b[^>]*\bw:hAnsi\s*=\s*"([^"]+)"', xml)
    if m:
        return m.group(1)
    m = re.search(r'<w:rFonts\b[^>]*\bw:asciiTheme\s*=\s*"([^"]+)"', xml)
    if m:
        return f"theme:{m.group(1)}"
    return None


def _extract_color(xml: str) -> str | None:
    m = re.search(r'<w:color\b[^>]*\bw:val\s*=\s*"([^"]+)"', xml)
    if m:
        v = m.group(1).lower()
        if v == "auto":
            return None
        if re.fullmatch(r"[0-9a-f]{6,8}", v):
            return _normalize_hex(v)
    m = re.search(r'<w:color\b[^>]*\bw:themeColor\s*=\s*"([^"]+)"', xml)
    if m:
        return f"theme:{m.group(1)}"
    return None


def _extract_size_pt(xml: str) -> float | int | None:
    m = re.search(r'<w:sz\b[^>]*\bw:val\s*=\s*"(\d+)"', xml)
    if not m:
        return None
    return _half_point_to_pt(int(m.group(1)))


def _detect_bool_toggle(xml: str, tag: str) -> bool:
    """OOXML boolean toggle: `<w:b/>`, `<w:b w:val="1"/>`, etc. The tag-name
    boundary guard avoids matching `<w:bCs/>` / `<w:iCs/>` complex-script
    toggles."""
    m = re.search(rf"<{tag}(?=[\s/>])([^>]*)?/?>", xml)
    if not m:
        return False
    attrs = m.group(1) or ""
    vm = re.search(r'\bw:val\s*=\s*"([^"]*)"', attrs)
    if not vm:
        return True  # bare `<w:b/>` is "true"
    v = vm.group(1).lower()
    return not (v in ("0", "false"))


def _parse_run_props_to_style(style_body: str) -> dict[str, Any]:
    m = re.search(r"<w:rPr\b[\s\S]*?</w:rPr>", style_body)
    rpr = m.group(0) if m else ""
    return {
        "font": _extract_font_name(rpr),
        "color": _extract_color(rpr),
        "sizePt": _extract_size_pt(rpr),
        "bold": _detect_bool_toggle(rpr, "w:b"),
        "italic": _detect_bool_toggle(rpr, "w:i"),
    }


# --------------------------------------------------------------------------
# styles.xml
# --------------------------------------------------------------------------


def _extract_doc_defaults(styles_xml: str) -> dict[str, Any]:
    dd = re.search(r"<w:docDefaults\b[\s\S]*?</w:docDefaults>", styles_xml)
    if not dd:
        return {"font": None, "sizePt": None}
    rpr_default = re.search(r"<w:rPrDefault\b[\s\S]*?</w:rPrDefault>", dd.group(0))
    if not rpr_default:
        return {"font": None, "sizePt": None}
    rpr = re.search(r"<w:rPr\b[\s\S]*?</w:rPr>", rpr_default.group(0))
    if not rpr:
        return {"font": None, "sizePt": None}
    return {"font": _extract_font_name(rpr.group(0)), "sizePt": _extract_size_pt(rpr.group(0))}


def _extract_styles(styles_xml: str) -> dict[str, Any]:
    by_id: dict[str, dict[str, Any]] = {}
    for m in re.finditer(r"<w:style\b([^>]*)>([\s\S]*?)</w:style>", styles_xml):
        open_attrs, inner = m.group(1), m.group(2)
        sid = re.search(r'\bw:styleId\s*=\s*"([^"]+)"', open_attrs)
        if not sid:
            continue
        style = _parse_run_props_to_style(inner)
        if not any((style["font"], style["color"], style["sizePt"], style["bold"], style["italic"])):
            continue
        by_id[sid.group(1)] = style
    return {"defaults": _extract_doc_defaults(styles_xml), "byId": by_id}


# --------------------------------------------------------------------------
# document.xml
# --------------------------------------------------------------------------


def _get_attrs(xml: str, tag: str, attrs: list[str]) -> dict[str, str | None]:
    """Read named attributes off the first `<tag …>` — attribute order in
    OOXML is not guaranteed, so match by name rather than position."""
    out: dict[str, str | None] = {a: None for a in attrs}
    m = re.search(rf"<{tag}\b([^>]*)/?>", xml)
    if not m:
        return out
    body = m.group(1)
    for a in attrs:
        am = re.search(rf'\b{re.escape(a)}\s*=\s*"([^"]+)"', body)
        if am:
            out[a] = am.group(1)
    return out


def _extract_page_geometry(document_xml: str) -> dict[str, Any] | None:
    size = _get_attrs(document_xml, "w:pgSz", ["w:w", "w:h"])
    if not size["w:w"] or not size["w:h"]:
        return None
    try:
        width_dxa = int(size["w:w"])
        height_dxa = int(size["w:h"])
    except (TypeError, ValueError):
        return None

    mar = _get_attrs(document_xml, "w:pgMar", ["w:top", "w:right", "w:bottom", "w:left"])

    def margin(key: str) -> float:
        v = mar[key]
        return _dxa_to_inches(int(v)) if v else 1

    return {
        "widthIn": _dxa_to_inches(width_dxa),
        "heightIn": _dxa_to_inches(height_dxa),
        "margins": {
            "top": margin("w:top"),
            "right": margin("w:right"),
            "bottom": margin("w:bottom"),
            "left": margin("w:left"),
        },
    }


def _extract_table_shadings(document_xml: str) -> dict[str, Any]:
    tables = re.findall(r"<w:tbl\b[\s\S]*?</w:tbl>", document_xml)
    shadings: list[str] = []
    seen: set[str] = set()
    for tbl in tables:
        for m in re.finditer(r'<w:shd\b[^>]*\bw:fill\s*=\s*"([0-9A-Fa-f]{6,8})"', tbl):
            v = m.group(1).lower()
            if v == "auto" or v == "ffffff":
                continue
            h = _normalize_hex(m.group(1))
            if h not in seen:
                seen.add(h)
                shadings.append(h)
    return {"count": len(tables), "shadings": shadings[:12]}


def _count_drawings(document_xml: str) -> int:
    return len(re.findall(r"<w:drawing\b", document_xml))


# --------------------------------------------------------------------------
# Assembly + public entry point
# --------------------------------------------------------------------------


def _build_structure(
    theme_xml: str | None,
    styles_xml: str | None,
    document_xml: str,
) -> dict[str, Any]:
    theme = extract_theme_colors(theme_xml)
    styles = (
        _extract_styles(styles_xml)
        if styles_xml
        else {"defaults": {"font": None, "sizePt": None}, "byId": {}}
    )

    headings: dict[str, Any] = {}
    named: dict[str, Any] = {}
    for sid, style in styles["byId"].items():
        if re.fullmatch(r"Heading\d", sid):
            headings[sid] = style
        elif sid in _KEEP_NAMED_STYLES:
            named[sid] = style
        elif _NOISE_STYLE_RE.search(sid):
            continue
        elif style["color"] or style["font"]:
            named[sid] = style

    return {
        "theme": theme,
        "defaults": styles["defaults"],
        "headings": headings,
        "namedStyles": named,
        "tables": _extract_table_shadings(document_xml),
        "images": {"count": _count_drawings(document_xml)},
        "page": _extract_page_geometry(document_xml),
    }


def extract_theme_colors(theme_xml: str | None) -> dict[str, str | None]:
    """The 12 standard theme slots from `theme1.xml`. Absent slots are `None`.

    A slot's color is `<a:srgbClr val="HEX"/>` (explicit) or
    `<a:sysClr … lastClr="HEX"/>` (system color, with the concrete value
    cached in `lastClr`). Scheme references inside a slot are not followed.
    """
    result: dict[str, str | None] = {field: None for field, _ in _THEME_SLOTS}
    if not theme_xml:
        return result
    clr_scheme = re.search(r"<a:clrScheme\b[\s\S]*?</a:clrScheme>", theme_xml)
    if not clr_scheme:
        return result
    block = clr_scheme.group(0)
    for field, tag in _THEME_SLOTS:
        slot = re.search(rf"<a:{tag}>([\s\S]*?)</a:{tag}>", block)
        if not slot:
            continue
        inner = slot.group(1)
        srgb = re.search(r'<a:srgbClr[^/]*val="([0-9A-Fa-f]{6,8})"', inner)
        if srgb:
            result[field] = _normalize_hex(srgb.group(1))
            continue
        sys_clr = re.search(r'<a:sysClr[^/]*lastClr="([0-9A-Fa-f]{6,8})"', inner)
        if sys_clr:
            result[field] = _normalize_hex(sys_clr.group(1))
    return result


def extract_docx_structure(data: bytes) -> dict[str, Any]:
    """Visual-design summary of a `.docx`: theme palette, default + heading
    fonts/colors, page geometry, table fills, and image count. Raises
    `ValueError` if the bytes are not a valid `.docx`."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("Not a valid .docx: not a zip archive") from exc
    with zf:
        names = set(zf.namelist())

        def read(path: str) -> str | None:
            return zf.read(path).decode("utf-8", "replace") if path in names else None

        document_xml = read(DOCUMENT_PATH)
        if document_xml is None:
            raise ValueError("Not a valid .docx: missing word/document.xml")
        return _build_structure(read(THEME_PATH), read(STYLES_PATH), document_xml)
