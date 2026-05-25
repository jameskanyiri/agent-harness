ASK_QUESTION_TOOL_DESCRIPTION = """
Ask the user 1–3 multiple-choice questions and wait for their answer.

Use this when you need the user to make a choice between clear options — it gives them a faster, cleaner way to respond than open-ended text, and it blocks until they answer.

When to use:
- You need the user to pick a direction (e.g. which approach to take).
- You need a yes/no or A/B/C decision before proceeding.
- You want to confirm understanding before an irreversible or outward-facing action.

When NOT to use:
- You need free-form input (names, descriptions, details) — just ask in a normal message.
- The answer needs nuance that can't fit in 2–4 short options.
- The choice has an obvious default or you can verify the answer yourself — don't ask needlessly.

Constraints:
- 1 to 3 questions per call; each question has 2 to 4 options.
- Keep questions and options in plain language — no file names, paths, or tool names.
- Set `multi_select` on a question when the user may pick more than one option.

The user can always pick "Other" to give custom text, so you don't need an explicit "Other" option."""
