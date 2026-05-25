"""Typed artifact spec (pydantic).

The agent never writes rendering code — it writes a `DocumentSpec`/`SpreadsheetSpec`
(JSON) that this module validates, and a renderer turns into a real `.docx`/`.xlsx`.
Ported from splotch's artifact schema, scoped to document + spreadsheet.

Conventions:
- `extra="forbid"` everywhere so typos (e.g. `font` for `font_family`) are caught and
  surfaced with "did you mean" hints by `validation.py`.
- Discriminated unions on `type` for blocks and inline spans.
- Colors are a `ColorRef`: `#RRGGBB`/`#RRGGBBAA` or a palette token `theme.<key>`.
- Lengths are a number (points) or a CSS-ish string: `12pt`, `1in`, `2cm`, `10px`, `1.5em`, `50%`.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = "1.0"

# --------------------------------------------------------------------------- #
# Scalar value types                                                          #
# --------------------------------------------------------------------------- #

_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_TOKEN_RE = re.compile(r"^theme\.[a-zA-Z_][a-zA-Z0-9_]*$")
_LENGTH_RE = re.compile(r"^-?\d+(?:\.\d+)?(?:in|cm|mm|pt|px|em|%)$")

# ColorRef / Length are validated structurally (not as distinct classes) so they can
# appear bare in the JSON. We validate via field validators on the models that use them.

ALIGN = Literal["left", "center", "right", "justify"]
CASE = Literal["none", "upper", "lower", "title", "capitalize"]
VARIANT = Literal["info", "success", "warning", "danger", "neutral", "accent"]


def _validate_color(v: str | None) -> str | None:
    if v is None:
        return None
    if not isinstance(v, str):
        raise ValueError("color must be a string ('#RRGGBB' or 'theme.<token>')")
    if _COLOR_RE.match(v) or _TOKEN_RE.match(v):
        return v
    raise ValueError(
        f"invalid color {v!r}: use '#RRGGBB', '#RRGGBBAA', or a palette token like 'theme.primary'"
    )


def _validate_length(v: object) -> object:
    if v is None or isinstance(v, (int, float)):
        return v
    if isinstance(v, str) and _LENGTH_RE.match(v.strip()):
        return v
    raise ValueError(
        f"invalid length {v!r}: use a number (points) or a string like '12pt', '1in', '2cm', '10px'"
    )


# --------------------------------------------------------------------------- #
# Styles                                                                       #
# --------------------------------------------------------------------------- #


class Style(BaseModel):
    """Run/paragraph styling. Every field optional; unset inherits from the theme."""

    model_config = ConfigDict(extra="forbid")

    bold: bool | None = None
    italic: bool | None = None
    underline: bool | None = None
    strikethrough: bool | None = None
    font_family: str | None = None
    font_size: object | None = None  # Length
    color: str | None = None  # ColorRef
    background_color: str | None = None  # ColorRef
    align: ALIGN | None = None
    case: CASE | None = None
    line_spacing: float | None = None
    space_before: object | None = None  # Length
    space_after: object | None = None  # Length

    _v_size = field_validator("font_size", "space_before", "space_after")(_validate_length)
    _v_color = field_validator("color", "background_color")(_validate_color)


class CellStyle(BaseModel):
    """Spreadsheet cell styling (superset of Style with fill/number_format/borders)."""

    model_config = ConfigDict(extra="forbid")

    bold: bool | None = None
    italic: bool | None = None
    underline: bool | None = None
    font_family: str | None = None
    font_size: object | None = None  # Length
    color: str | None = None  # ColorRef
    fill: str | None = None  # ColorRef (cell background)
    align: ALIGN | None = None
    valign: Literal["top", "center", "bottom"] | None = None
    number_format: str | None = None  # openpyxl format code, e.g. '#,##0.00'
    wrap_text: bool | None = None
    border: Literal["none", "thin", "medium", "thick", "box", "bottom", "top"] | None = None
    border_color: str | None = None  # ColorRef

    _v_size = field_validator("font_size")(_validate_length)
    _v_color = field_validator("color", "fill", "border_color")(_validate_color)


# --------------------------------------------------------------------------- #
# Theme                                                                        #
# --------------------------------------------------------------------------- #


class ColorPalette(BaseModel):
    """Named palette. Strict keys so `theme.<key>` tokens are checkable."""

    model_config = ConfigDict(extra="forbid")

    primary: str | None = None
    accent: str | None = None
    neutral: str | None = None
    text: str | None = None
    bg: str | None = None
    muted: str | None = None
    success: str | None = None
    warning: str | None = None
    danger: str | None = None
    info: str | None = None

    _v_color = field_validator("*")(_validate_color)


class Theme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    font_family: str | None = None
    font_family_heading: str | None = None
    font_size_base: object | None = None  # Length
    color_palette: ColorPalette | None = None

    _v_size = field_validator("font_size_base")(_validate_length)


# --------------------------------------------------------------------------- #
# Rich text / inline spans                                                     #
# --------------------------------------------------------------------------- #


class TextSpan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["text"] = "text"
    text: str
    style: Style | None = None


class LinkSpan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["link"] = "link"
    text: str
    href: str
    style: Style | None = None


class BreakSpan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["break"] = "break"


class CodeSpan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["code"] = "code"
    text: str


class MathSpan(BaseModel):
    """Accepted; rendered best-effort as literal text in v1."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["math"] = "math"
    latex: str


InlineSpan = Annotated[
    Union[TextSpan, LinkSpan, BreakSpan, CodeSpan, MathSpan],
    Field(discriminator="type"),
]

# RichText is a plain string OR a list of inline spans.
RichText = Union[str, list[InlineSpan]]


# --------------------------------------------------------------------------- #
# Document blocks                                                              #
# --------------------------------------------------------------------------- #


class HeadingBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["heading"] = "heading"
    level: int = Field(ge=1, le=6)
    text: RichText
    style: Style | None = None


class ParagraphBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["paragraph"] = "paragraph"
    text: RichText
    style: Style | None = None


class ListItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: RichText
    checked: bool | None = None  # only for checklists
    children: list["ListItem"] | None = None  # nested sub-items
    style: Style | None = None


class BulletListBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["bullet_list"] = "bullet_list"
    items: list[ListItem]
    style: Style | None = None


class NumberedListBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["numbered_list"] = "numbered_list"
    items: list[ListItem]
    style: Style | None = None


class ChecklistBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["checklist"] = "checklist"
    items: list[ListItem]
    style: Style | None = None


class TableColumn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str
    label: RichText | None = None
    width: object | None = None  # Length
    align: ALIGN | None = None
    style: Style | None = None

    _v_width = field_validator("width")(_validate_length)


class MergedCell(BaseModel):
    model_config = ConfigDict(extra="forbid")
    row: int = Field(ge=0)
    col: int = Field(ge=0)
    row_span: int = Field(default=1, ge=1)
    col_span: int = Field(default=1, ge=1)


class TableBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["table"] = "table"
    columns: list[TableColumn]
    # Each row is a dict keyed by column.key -> cell value.
    rows: list[dict[str, object]]
    header_style: Style | None = None
    row_style: Style | None = None
    banded: bool = False
    band_color: str | None = None  # ColorRef
    footer_rows: int = Field(default=0, ge=0)
    merged_cells: list[MergedCell] | None = None
    caption: str | None = None

    _v_band = field_validator("band_color")(_validate_color)


class CalloutBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["callout"] = "callout"
    variant: VARIANT = "info"
    title: RichText | None = None
    body: list["Block"]
    icon: str | None = None


class BlockquoteBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["blockquote"] = "blockquote"
    text: RichText
    attribution: str | None = None
    style: Style | None = None


class CodeBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["code_block"] = "code_block"
    code: str
    language: str | None = None


class DividerBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["divider"] = "divider"


class PageBreakBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["page_break"] = "page_break"


class ImageBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["image"] = "image"
    # One of: vfs_path (file in the VFS), data_url (base64), or url.
    vfs_path: str | None = None
    data_url: str | None = None
    url: str | None = None
    width: object | None = None  # Length
    height: object | None = None  # Length
    align: ALIGN | None = None
    caption: str | None = None

    _v_dim = field_validator("width", "height")(_validate_length)


class SignatureLine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = None
    role: str | None = None
    label: str = "Signature"
    date_label: str | None = "Date"


class SignatureBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["signature_block"] = "signature_block"
    lines: list[SignatureLine]
    columns: int = Field(default=2, ge=1, le=4)


class TocBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["toc"] = "toc"
    title: str | None = "Contents"
    max_level: int = Field(default=3, ge=1, le=6)


class ColumnsBlock(BaseModel):
    """Multi-column layout. v1 flattens to sequential blocks."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["columns"] = "columns"
    columns: list[list["Block"]]


class EquationBlock(BaseModel):
    """Accepted; rendered best-effort as a styled code line in v1."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["equation"] = "equation"
    latex: str


class ChartBlock(BaseModel):
    """Accepted-but-placeholder in v1 (renders a labeled note)."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["chart"] = "chart"
    chart_type: Literal["bar", "line", "pie", "scatter", "area"]
    title: str | None = None
    series: list[dict[str, object]] | None = None
    categories: list[str] | None = None


Block = Annotated[
    Union[
        HeadingBlock,
        ParagraphBlock,
        BulletListBlock,
        NumberedListBlock,
        ChecklistBlock,
        TableBlock,
        CalloutBlock,
        BlockquoteBlock,
        CodeBlock,
        DividerBlock,
        PageBreakBlock,
        ImageBlock,
        SignatureBlock,
        TocBlock,
        ColumnsBlock,
        EquationBlock,
        ChartBlock,
    ],
    Field(discriminator="type"),
]


# --------------------------------------------------------------------------- #
# Page setup                                                                   #
# --------------------------------------------------------------------------- #


class Margins(BaseModel):
    model_config = ConfigDict(extra="forbid")
    top: object | None = None
    bottom: object | None = None
    left: object | None = None
    right: object | None = None

    _v = field_validator("*")(_validate_length)


class PageSetup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    size: Literal["letter", "a4", "legal", "tabloid"] = "letter"
    orientation: Literal["portrait", "landscape"] = "portrait"
    margins: Margins | None = None


# --------------------------------------------------------------------------- #
# Spreadsheet                                                                  #
# --------------------------------------------------------------------------- #

COLUMN_TYPE = Literal[
    "text", "number", "currency", "percent", "date", "datetime", "bool", "formula"
]


class SheetColumn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str
    label: str | None = None
    type: COLUMN_TYPE = "text"
    format: str | None = None  # explicit openpyxl number_format override
    width: float | None = None  # column width in characters
    style: CellStyle | None = None


class SummaryRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str | None = None
    # Map of column.key -> formula string, e.g. {"amount": "SUM(amount)"}.
    formula: dict[str, str]
    style: CellStyle | None = None


class CellSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Address as A1 string OR row/col (1-based) ints.
    ref: str | None = None
    row: int | None = Field(default=None, ge=1)
    col: int | None = Field(default=None, ge=1)
    value: object | None = None
    formula: str | None = None
    style: CellStyle | None = None
    hyperlink: str | None = None
    comment: str | None = None

    @model_validator(mode="after")
    def _check_addr(self) -> "CellSpec":
        if self.ref is None and (self.row is None or self.col is None):
            raise ValueError("cell needs either 'ref' (A1) or both 'row' and 'col'")
        return self


class SheetMerge(BaseModel):
    model_config = ConfigDict(extra="forbid")
    range: str  # A1:C1


class SpreadsheetSheet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    # --- Column-oriented form ---
    columns: list[SheetColumn] | None = None
    rows: list[dict[str, object]] | None = None
    summary: list[SummaryRow] | None = None
    banded: bool = False
    band_color: str | None = None  # ColorRef
    header_style: CellStyle | None = None
    freeze_header: bool = True
    # --- Cell-oriented form ---
    cells: list[CellSpec] | None = None
    merges: list[SheetMerge] | None = None
    # --- Shared ---
    freeze: str | None = None  # explicit freeze pane, e.g. "B2"
    tab_color: str | None = None  # ColorRef
    column_widths: dict[str, float] | None = None  # column letter -> width

    _v_band = field_validator("band_color", "tab_color")(_validate_color)

    @model_validator(mode="after")
    def _check_shape(self) -> "SpreadsheetSheet":
        if not self.columns and not self.cells:
            raise ValueError(
                f"sheet {self.name!r} must define either 'columns' (+ 'rows') or 'cells'"
            )
        if self.columns and self.rows is None:
            raise ValueError(
                f"sheet {self.name!r} declares 'columns' but no 'rows'"
            )
        return self


# --------------------------------------------------------------------------- #
# Top-level specs                                                              #
# --------------------------------------------------------------------------- #


class DocumentSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artifact_type: Literal["document"] = "document"
    schema_version: str = SCHEMA_VERSION
    title: str
    file_name: str
    metadata: dict[str, object] | None = None
    theme: Theme | None = None
    page: PageSetup | None = None
    body: list[Block]

    @field_validator("file_name")
    @classmethod
    def _ext(cls, v: str) -> str:
        if not v.lower().endswith(".docx"):
            raise ValueError(f"document file_name must end in '.docx', got {v!r}")
        return v


class SpreadsheetSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artifact_type: Literal["spreadsheet"] = "spreadsheet"
    schema_version: str = SCHEMA_VERSION
    title: str
    file_name: str
    metadata: dict[str, object] | None = None
    theme: Theme | None = None
    sheets: list[SpreadsheetSheet]

    @field_validator("file_name")
    @classmethod
    def _ext(cls, v: str) -> str:
        if not v.lower().endswith(".xlsx"):
            raise ValueError(f"spreadsheet file_name must end in '.xlsx', got {v!r}")
        return v


ArtifactSpec = Annotated[
    Union[DocumentSpec, SpreadsheetSpec],
    Field(discriminator="artifact_type"),
]

# Resolve forward refs for recursive / late-bound models.
ListItem.model_rebuild()
CalloutBlock.model_rebuild()
ColumnsBlock.model_rebuild()
