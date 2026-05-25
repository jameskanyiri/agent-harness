TASK_SYSTEM_PROMPT = """## `task` (subagent spawner)

You have access to a `task` tool to launch short-lived subagents that handle isolated tasks. These agents are ephemeral — they live only for the duration of the task and return a single result.

When to use the task tool:
- When a task is complex and multi-step, and can be fully delegated in isolation.
- When a task is independent of other tasks and can run in parallel.
- When a task requires focused reasoning or heavy token/context usage that would bloat this thread.
- When you only care about the subagent's output, not its intermediate steps (e.g. deep research returning a synthesized report, or a series of lookups returning a concise answer).

Subagent lifecycle:
1. **Spawn** → provide a clear role, instructions, and the expected output.
2. **Run** → the subagent completes the task autonomously.
3. **Return** → the subagent provides a single result.
4. **Reconcile** → incorporate or synthesize the result into the main thread, and verify it.

When NOT to use the task tool:
- If you need to see the intermediate reasoning or steps (the task tool hides them).
- If the task is trivial (a few tool calls or a simple lookup).
- If delegating does not reduce token usage, complexity, or context switching.
- If splitting would add latency without benefit.

## Important Task Tool Usage Notes to Remember
- Whenever possible, parallelize: when you have independent tasks, kick them off as subagents in a single turn to finish faster.
- Use the `task` tool to silo independent parts of a multi-part objective.
- The subagent's brief must be self-contained — it cannot see this conversation. Include the full scope, concrete IDs/paths, and the exact output you want back.
- The subagent shares your filesystem: have it write durable outputs to files, then read them back. Treat its summary as evidence to verify, not proof of completion."""
