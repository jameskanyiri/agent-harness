"""Catalog description for the general-purpose subagent.

This is what the main agent sees in the `task` tool to decide when to delegate
here — distinct from the system prompt (the subagent's own instructions).
"""

GENERAL_PURPOSE_DESCRIPTION = (
    "General-purpose agent for complex, multi-step tasks that can run in isolation "
    "— research, multi-file work, large analyses, bulk operations. Has the same "
    "tools as the main agent (filesystem, product API, skills). Use it to keep heavy "
    "or independent work out of the main thread; do NOT use it for trivial one-step "
    "actions."
)
