TASK_TOOL_DESCRIPTION = """
Launch an ephemeral subagent to handle a complex, multi-step task with an isolated context window, then return a single result.

Available agent types and the tools they have access to:
{available_agents}

You must specify a `subagent_type` to select which agent to use.

## Usage notes:
1. Launch multiple agents concurrently whenever possible — use a single turn with multiple `task` calls — to maximize performance.
2. When an agent is done it returns ONE message. That result is NOT shown to the user; to surface it, send your own concise summary back to the user.
3. Each invocation is stateless: you can't send follow-up messages, and the agent can't reach you except through its final report. Put a highly detailed, self-contained brief in `description`, and specify exactly what the agent should return.
4. The agent shares your filesystem — have it write durable outputs to files and read them back. Its outputs can generally be trusted, but verify the files for anything consequential.
5. Clearly tell the agent whether you want it to create content, perform analysis, or just research/read — it does not know the user's intent.
6. With only the general-purpose agent available, use it for any complex, isolatable task: it has the same capabilities as you and keeps heavy work out of your context."""
