from pydantic import BaseModel, Field


class Option(BaseModel):
    """A single selectable answer option."""

    label: str = Field(
        min_length=1,
        description="Short option label shown on the button (1–5 words).",
    )
    description: str = Field(
        description="One-sentence explanation of what choosing this option means.",
    )
