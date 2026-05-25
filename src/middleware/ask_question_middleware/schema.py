from pydantic import BaseModel, Field


class Question(BaseModel):
    """A single multiple-choice question for the user."""

    question: str = Field(
        description="The question shown to the user. Plain, non-technical language.",
    )
    options: list[str] = Field(
        description="2 to 4 short answer choices (2–5 words each).",
        min_length=2,
        max_length=4,
    )
    multi_select: bool = Field(
        default=False,
        description="If true, the user may pick more than one option; otherwise exactly one.",
    )
