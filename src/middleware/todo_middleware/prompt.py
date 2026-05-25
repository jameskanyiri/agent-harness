WRITE_TODOS_SYSTEM_PROMPT = """
## `write_todos` — Live Progress Tracker

`write_todos` maintains a tactical, in-state checklist that tracks *what's pending, what's in progress, and what's done* in real time. Use it to plan and drive multi-step work and to give the user visibility into your progress.

Each todo has `id`, `content`, and `status` (`pending` / `in_progress` / `completed`). The whole list is replaced on every call, so include every live entry each time you write.

### When You MUST Use It
- Any task that takes **3 or more distinct steps** — call `write_todos` BEFORE your first action.
- Multi-step or multi-resource operations where order and progress matter.
- When the user provides several tasks at once, or explicitly asks for a list.

### When to Skip It
- Single lookups or quick one-off actions.
- Anything that needs only 1–2 tool calls.
- Purely conversational or informational requests.

### How to Use It
1. Write the full list BEFORE executing any steps.
2. Set the first task to `in_progress` immediately.
3. After finishing each task, call `write_todos` again to mark it `completed` and set the next to `in_progress`.
4. Do NOT batch completions — mark each task done as soon as it is done.
5. Revise the list as you learn new information: add, drop, or rewrite upcoming todos.
6. Keep at least one task `in_progress` until everything is complete.

### Rules
- Never call `write_todos` multiple times in parallel — the call replaces the whole list, so parallel calls are ambiguous.
- Only mark a task `completed` when it is fully done. If blocked, keep it `in_progress` and add a task describing the blocker.
- Don't change tasks already marked `completed`.
"""
