ASK_QUESTION_TOOL_DESCRIPTION = """
Ask the user ONE multiple-choice question and wait for their answer.

Use this when you need the user to make a choice between clear options — it gives them a faster, cleaner way to respond than open-ended text, and it blocks until they answer.

When to use:
- You need the user to pick a direction (e.g. which approach to take).
- You need a yes/no or A/B/C decision before proceeding.
- You want to confirm understanding before an irreversible or outward-facing action.

When NOT to use:
- You need free-form input (names, descriptions, details) — just ask in a normal message.
- The choice has an obvious default or you can verify the answer yourself — don't ask needlessly.

Arguments:
- `question`: the full question to ask (end it with a question mark). Plain, non-technical language.
- `header`: a very short chip/tag for the question (≤ 12–16 characters), e.g. "Auth method", "Scope".
- `options`: 2 to 4 mutually-exclusive options. Each option has a short `label` (1–5 words) and a one-sentence `description` of what choosing it means.
- `multi_select`: set true when the user may pick more than one option (phrase the question accordingly). Defaults to single-select.

The user can always pick "Other" to give custom text, so you don't need an explicit "Other" option."""
