THINK_SYSTEM_PROMPT = """
## `think` — Reflection Scratchpad

You have a `think` tool for strategic reflection. It performs no action and changes nothing — it records a thought so you can pause and reason between steps. Reflecting in the open improves reliability on complex, multi-step work.

Use it as a deliberate pause — especially **after each significant tool call** (a search, query, or large/ambiguous result) and before consequential decisions. A good reflection answers:
- **Findings** — what key information or results did I just get?
- **Gaps** — what crucial information or steps am I still missing?
- **Quality** — do I have enough to act or answer well?
- **Decision** — continue (and with what), or proceed to act/answer?

Also reflect before an irreversible or outward-facing action (to confirm it's the right call) and before reporting a task complete (to verify your work against what was asked).

Keep thoughts focused and brief. Don't narrate trivial or obvious steps — for simple tasks, just act."""
