WRITE_TODOS_TOOL_DESCRIPTION = """
Use this tool to create and manage a structured task list for your current work session. It helps you track progress, organize complex work, and give the user visibility into what's done and what's next.

Only use it when it helps you stay organized. If the request is trivial and takes fewer than 3 steps, just do the task directly — don't use this tool.

## When to Use
- Complex, multi-step tasks (3 or more distinct steps or actions).
- Tasks that require planning or several operations.
- When the user explicitly asks for a todo list, or hands you multiple tasks at once.
- When the plan may need revising as early steps reveal new information.

## When NOT to Use
- A single, straightforward task.
- Trivial work where tracking adds no value.
- Anything completable in fewer than 3 steps.
- Purely conversational or informational requests.

## How to Use
1. Mark a task `in_progress` BEFORE you start working on it.
2. Mark it `completed` immediately after finishing — don't batch completions.
3. Update upcoming tasks as you learn: add new ones, drop irrelevant ones. Don't edit tasks already completed.
4. You can make several updates in one call (e.g. complete one task and start the next).

## Task States
- `pending`: not started.
- `in_progress`: actively being worked on. Keep at least one until everything is done; have several only if they are independent.
- `completed`: fully finished.

## Completion Rules
Only mark a task `completed` when it is fully accomplished. If you hit an error or blocker, keep it `in_progress` and add a new task describing what must be resolved. Never mark something complete when the work is partial, blocked, or doesn't meet quality standards.

The whole list is replaced on every call — always pass the complete set of live todos."""
