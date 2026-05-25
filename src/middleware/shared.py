"""Shared constants for harness middleware tools."""

# Description for the `activity` parameter present on every tool. The model fills
# it on each call; a UI surfaces it as a live "what the agent is doing" label.
ACTIVITY_PARAM_DESCRIPTION = (
    "A short, present-continuous label of what you're doing, shown to the user "
    "while this tool runs. Pattern: '<verb-ing> <subject>', under ~6 words. "
    "Examples: 'Reading the Q3 summary', 'Listing the reports folder', "
    "'Drafting the import plan'. Avoid bare verbs or raw paths."
)
