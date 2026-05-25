ASK_QUESTION_SYSTEM_PROMPT = """
## `ask_question`

Use the `ask_question` tool to put 1–3 multiple-choice questions to the user and wait for their answer. Reach for it when a decision genuinely changes what you do next and you can't settle it yourself:

- Choosing between approaches with real trade-offs.
- Confirming before an irreversible or outward-facing action.
- Resolving an ambiguity you can't infer from context.

Don't ask when there's a sensible default, when you can verify the answer yourself, or when you just need free-form text (ask that in a normal message). Prefer one well-framed batch of questions over many round-trips."""
