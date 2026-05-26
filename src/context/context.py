
from __future__ import annotations

from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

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
    """Common runtime context shared by every host app. Subclass to extend.

    Hosts send this context as JSON with **camelCase** keys (the web client
    forwards `userId`, `organizationId`, `modelId`, …). The LangGraph server
    validates the incoming context against this model's JSON schema *before* the
    graph runs, and that schema is built from each field's alias — so we generate
    a camelCase alias for every field via `alias_generator=to_camel`. Without it,
    camelCase keys are silently dropped at the API boundary (only `cookie` slipped
    through, by matching its own name), leaving the agent without its user id.
    `populate_by_name` keeps the snake_case field names usable from Python.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        protected_namespaces=(),
    )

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
    # Aliases (userId, organizationId, …) come from the model-wide camelCase
    # alias_generator above, so the web client's keys land here directly.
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
    # The camelCase of "model" is just "model", but the web client sends "modelId"
    # — so pin the alias explicitly (overriding the model-wide generator).
    model: SupportedModel = Field(
        default=DEFAULT_MODEL,
        alias="modelId",
        description="Provider-qualified model id to route this run to. Must be one "
        f"of SUPPORTED_MODELS (spans OpenAI and Anthropic); defaults to {DEFAULT_MODEL}. "
        "Resolved by the LLM selector via LangChain's init_chat_model.",
    )

    @field_validator("model", mode="before")
    @classmethod
    def _coerce_supported_model(cls, value: object) -> object:
        """Resolve the run's model id, tolerating the shapes clients send.

        Accepts a fully-qualified id ("anthropic:claude-opus-4-7") or a bare
        name without the provider prefix ("claude-opus-4-7" — what the web
        client sends as `modelId`). Unknown or missing values fall back to the
        default so a run never fails on model selection.
        """
        if value in SUPPORTED_MODELS:
            return value
        if isinstance(value, str):
            for supported in SUPPORTED_MODELS:
                if supported.split(":", 1)[1] == value:
                    return supported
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
    # The api tools' base URL is infrastructure config, not per-run context: it
    # comes only from the API_BASE_URL env var (see api_middleware/http.py), so
    # there is intentionally no api_base_url field here.
 
 