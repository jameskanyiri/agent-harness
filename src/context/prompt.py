"""The product layer: a general, product-agnostic prompt the host can override.

The harness is generic — it doesn't ship a registry of known products. A run names
its product with a free string (`Context.product`) and may supply product-specific
knowledge via `Context.product_instructions`. When the host supplies nothing, the
agent falls back to `GENERAL_PRODUCT_INSTRUCTIONS` below: a sensible default profile
for a typical product (project-management-style work management), generic enough to
apply broadly and meant to be replaced with real product specifics.

Kept free of any dependency on `context.py` so `context.py` can import from here
without a cycle.
"""

from __future__ import annotations

DEFAULT_PRODUCT_NAME = "the product"


# A general product profile, used when the host gives no `product_instructions`.
# `{product}` is filled with the product name. Project management is the
# illustrative domain — the heuristics generalize to most products.
GENERAL_PRODUCT_INSTRUCTIONS = """## About {product}

You operate inside {product}, a software product its users rely on to get real work
done. Treat the product's own records and tools as authoritative, and act within the
user's current scope (their workspace, project, or active record) unless they tell you
otherwise.

This is a general product profile. When the host application supplies its own product
instructions, they replace this section with the specifics of that product's domain,
objects, and rules.

### Domain model (typical)

Most products organize work as a hierarchy of records. A project-management product,
for example, runs workspaces -> projects -> tasks, with comments, files, assignments,
and due dates hanging off them. Learn the real objects and relationships from the
available tools and the user's wording before assuming — the shape above is only a
common example.

### Operating heuristics

When investigating **status or what's at risk**, prioritize:
- blockers and unresolved dependencies
- overdue or slipping items
- pending approvals or sign-offs
- recent updates, decisions, and owner changes
- items with no clear owner

When deciding **next actions**, prioritize:
- urgent, incomplete work
- blockers holding up other work
- recent decisions that imply follow-ups
- stale or conflicting context that needs reconciliation

When judging **trust**, treat as low-signal:
- outdated summaries and duplicate notes
- old plans that conflict with current records
- completed items still referenced as active

The product's live records are the source of truth; summaries and memory are only
hints — verify before consequential actions."""


def get_product_instructions(
    product_instructions: str | None, product: str | None = None
) -> str:
    """Return the product-knowledge block for a run.

    Host-supplied `product_instructions` win; otherwise fall back to the general
    product profile, personalized with the product name.
    """
    if product_instructions and product_instructions.strip():
        return product_instructions
    return GENERAL_PRODUCT_INSTRUCTIONS.format(product=product or DEFAULT_PRODUCT_NAME)
