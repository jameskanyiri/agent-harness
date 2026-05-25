
from __future__ import annotations

from typing import Literal, get_args

from pydantic import BaseModel, Field, field_validator

from .prompt import DEFAULT_PRODUCT_NAME


# Models the harness can route to, spanning both providers. The "provider:model"
# format lets LangChain's init_chat_model resolve them directly. To add a model,
# extend the Literal — SUPPORTED_MODELS is derived from it so the selectable menu
# has a single source of truth.
SupportedModel = Literal[
    "anthropic:claude-opus-4-7",
    "anthropic:claude-sonnet-4-6",
    "anthropic:claude-haiku-4-5",
    "openai:gpt-5.4",
    "openai:gpt-5.4-mini",
]

# Tuple of every selectable model id; use for menus, validation, and `in` checks.
SUPPORTED_MODELS: tuple[SupportedModel, ...] = get_args(SupportedModel)

DEFAULT_MODEL: SupportedModel = "anthropic:claude-opus-4-7"




class Context(BaseModel):
    """Common runtime context shared by every host app. Subclass to extend."""

    # ── Persona — who the agent is, per product ─────────────────────────────
    product: str | None = Field(
        default=None,
        description="Name of the product (and company) this agent is deployed for, "
        "e.g. 'Splotch' or 'Acme Projects'. Free text — the harness is "
        "product-agnostic and keeps no registry of known products. Used as the "
        "display/company name in the agent's identity and to personalize the general "
        "product prompt. Supply product-specific knowledge via product_instructions; "
        "leave unset to present generically as 'the product'.",
    )
    agent_name: str = Field(
        default="Assistant",
        description="The name the agent goes by in this deployment.",
    )
    agent_role: str = Field(
        default="a helpful assistant",
        description="One-line role/mandate that shapes the agent's behavior.",
    )
    product_instructions: str | None = Field(
        default=None,
        description="The product-knowledge layer that tailors the generic agent to a "
        "specific product: what the product is, its domain model (key entities and "
        "workflows), and how to operate within it. The base prompt makes a capable "
        "agent; this makes it *this product's* agent. Appended after the shared "
        "BASE_INSTRUCTIONS and supplied by the host app, so the harness itself stays "
        "product-agnostic. Plain markdown. When omitted, the agent falls back to a "
        "general product profile (see context/prompt.py).",
    )

    @property
    def company_name(self) -> str:
        """Display/company name the agent represents — the product name, or a
        generic fallback when unset."""
        return self.product or DEFAULT_PRODUCT_NAME

    # ── Principal — who the agent is acting as ──────────────────────────────
    user_id: str | None = Field(
        default=None,
        description="Stable ID of the user this run acts on behalf of.",
    )
    user_name: str = Field(
        default="No user name",
        description="Best available display name for the current user.",
    )
    user_email: str | None = Field(
        default=None,
        description="Current user's email address, when available.",
    )

    # ── Host / tenant scope ─────────────────────────────────────────────────
    organization_id: str | None = Field(
        default=None,
        description="Top-level tenant/org UUID for the active scope.",
    )
    workspace_id: str | None = Field(
        default=None,
        description="Optional secondary scope within an org (workspace/team/space).",
    )

    # ── Model selection ─────────────────────────────────────────────────────
    model: SupportedModel = Field(
        default=DEFAULT_MODEL,
        description="Provider-qualified model id to route this run to. Must be one "
        f"of SUPPORTED_MODELS (spans OpenAI and Anthropic); defaults to {DEFAULT_MODEL}. "
        "Resolved by the LLM selector via LangChain's init_chat_model.",
    )

    @field_validator("model", mode="before")
    @classmethod
    def _coerce_supported_model(cls, value: object) -> object:
        """Fall back to the default for unknown/None values from clients."""
        if value in SUPPORTED_MODELS:
            return value
        return DEFAULT_MODEL

    # ── Auth — pluggable; populate only what your backend needs ─────────────
    # Auth shapes differ across hosts (JWT vs forwarded cookie), so the base
    # exposes the union of common credential channels, all optional. A host
    # needing a different scheme adds its own field in a subclass.
    access_token: str | None = Field(
        default=None,
        description="User credential the agent replays on backend calls (JWT/bearer).",
    )
    refresh_token: str | None = Field(
        default=None,
        description="Token for minting a fresh access token mid-run, when applicable.",
    )
    cookie: str | None = Field(
        default=None,
        description="Forwarded browser cookie header for session-cookie auth "
        "(serialized 'name=value; name=value', ready for a Cookie: header).",
    )

    # ── Product API ──────────────────────────────────────────────────────────
    api_base_url: str | None = Field(
        default=None,
        description="Base URL of the product API the api tools (create/read/update/"
        "delete) call. Falls back to the API_BASE_URL env var when unset. Ignored "
        "for endpoints already given as absolute http(s):// URLs.",
    )
 
 