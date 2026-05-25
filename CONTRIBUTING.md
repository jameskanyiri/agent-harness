# Contributing

Thanks for your interest in improving the Agent Harness! This is an early-stage project, so issues, ideas, and pull requests are all welcome.

## Development setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env   # set ANTHROPIC_API_KEY (and/or OPENAI_API_KEY)
uv run langgraph dev   # serves the "agent" graph locally
```

## Project conventions

- **Capabilities are middleware.** Each feature lives in its own folder under `src/middleware/` and is an `AgentMiddleware`. To add one, write the middleware and register it in the list in `src/agent.py`. Mind the order — `DynamicPromptMiddleware` *sets* the system prompt and must run first; the others *append*.
- **Keep the harness product-agnostic.** Nothing in `src/` should hard-code a specific product's domain. Product specifics belong in the runtime `Context` (`product`, `product_instructions`), supplied by the host app.
- **Tools take an `activity` argument** — a short present-tense label (e.g. "Drafting the report") shown to the user while the tool runs.
- **Match the surrounding style.** Comment density, naming, and structure should look like the code already there.

## Submitting changes

1. Branch off `main`.
2. Make your change with a clear, focused scope.
3. Verify the graph still builds: `uv run python -c "from src.agent import agent; print(type(agent).__name__)"`.
4. Open a PR describing **what** changed and **why**. Note anything you couldn't verify.

## Reporting issues

When filing a bug, include what you ran, what you expected, what happened (with any traceback), and your environment (OS, Python version). For feature requests, describe the use case before the proposed solution.
