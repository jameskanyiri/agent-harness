# Agent Harness

A reusable, product-agnostic agent harness built on [LangChain v1](https://docs.langchain.com/) and [LangGraph](https://langchain-ai.github.io/langgraph/). It gives you a capable general-purpose agent — filesystem, skills, sub-agents, human-in-the-loop, multi-provider models, polished document generation — out of the box, and lets you tailor it to a specific product by passing runtime context, not by forking the code.

The same graph can power a project-management copilot, a NetSuite automation builder, or a procurement assistant. What changes between them is the **runtime `Context`** (product name, instructions, model, auth) — the harness itself stays generic.

> Status: early, pre-1.0. APIs may change.

---

## Highlights

- **Multi-provider models** — route to Anthropic or OpenAI per run via a single `Context.model` field; swap models mid-conversation with no code change.
- **Composable middleware** — every capability is an `AgentMiddleware`, so you add/remove features by editing one list.
- **In-state virtual filesystem** — read/write/edit/glob/grep over a per-conversation filesystem, with automatic offloading of oversized tool results.
- **Spec-driven document generation** — produce polished, themed `.docx`/`.xlsx` from a validated typed spec (styled tables, callouts, signature blocks, currency/percent formats, summary formulas) — not flat one-shot output.
- **Skills** — progressive-disclosure skill library (Word/Excel/PowerPoint authoring, skill authoring) discovered from disk; bring your own.
- **Sub-agents** — delegate work to specialized agents via a `task` tool.
- **Human-in-the-loop** — ask the user structured multiple-choice questions mid-run via an interrupt-based tool.
- **Product API tools** — generic create/read/update/delete tools the agent uses against your backend.

## Architecture

The agent is a `create_agent(...)` graph whose behavior is assembled from middleware (`src/agent.py`). Order matters — the prompt-setter runs first, everything else appends to the system prompt:

| Middleware | What it adds |
|---|---|
| `DynamicPromptMiddleware` | **Sets** the system prompt from the `Context` (identity + base behavior + product layer + runtime grounding). |
| `TodoListMiddleware` | A scratch to-do list the agent maintains for multi-step work. |
| `ThinkMiddleware` | A `think` tool for explicit reflection/planning. |
| `FilesystemMiddleware` | The virtual filesystem (`ls`/`read_file`/`write_file`/`edit_file`/`glob`/`grep`), `parse_document`/`create_document`, the spec-driven `render_artifact`, and large-result offloading. |
| `ApiMiddleware` | `create`/`read`/`update`/`delete` tools against your product API. |
| `SkillsMiddleware` | Advertises a skills catalog and serves skill files from disk. |
| `SubagentMiddleware` | A `task` tool to delegate to sub-agents. |
| `AskQuestionMiddleware` | An interrupt-based `ask_question` tool for human-in-the-loop choices. |
| `DynamicModelMiddleware` | Selects the model per run from `Context.model`. |

The **product layer** is the key idea: the base prompt makes a capable agent; `Context.product` (a free-text name) + `Context.product_instructions` (markdown) make it *your product's* agent. When no instructions are supplied, a sensible general product profile is used. See `src/context/`.

## Quickstart

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
# 1. Install dependencies
uv sync

# 2. Configure environment
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY (and/or OPENAI_API_KEY)

# 3. Run the dev server (serves the graph "agent" at http://localhost:2024)
uv run langgraph dev
```

Then open [LangGraph Studio](https://langchain-ai.github.io/langgraph/cloud/how-tos/studio/quick_start/) or invoke the graph from the SDK. See `notebooks/` for a worked JavaScript/TypeScript SDK invocation guide (streaming, threads, interrupts).

## Configuring a run

Everything product-specific is passed as `Context` at invocation time (nothing is hard-coded in the graph):

```python
from src.context.context import Context

context = Context(
    product="Acme Projects",
    agent_name="Ace",
    agent_role="a project copilot",
    product_instructions="## Acme Projects\nWorkspaces contain projects contain tasks…",
    model="anthropic:claude-opus-4-7",   # or "openai:gpt-5.4", etc.
    user_name="Jane Doe",
    api_base_url="https://api.acme.example",
)
```

Supported models live in `SupportedModel` (`src/context/context.py`) — extend that `Literal` to add more. Auth fields (`access_token`/`refresh_token`/`cookie`) are optional channels the API tools replay against your backend.

## Skills

Skills are progressive-disclosure capability packs discovered from `src/skills/` (any directory with a `SKILL.md`). Bundled **foundation skills**: `docx`, `xlsx`, `pptx`, and `skill-creator` (authoring new skills). Empty category folders (`product-skills`, `team-skills`, `partner-skills`) are there for you to fill. The agent sees only each skill's name + description until it chooses to open one.

## Project layout

```
src/
├── agent.py                  # the compiled graph (middleware assembly)
├── context/                  # Context model + the product layer (prompt)
├── middleware/               # one folder per capability (see table above)
│   ├── filesystem_middleware/
│   │   └── artifacts/        # spec-driven docx/xlsx generation engine
│   └── …
└── skills/                   # the skills library (foundation + your categories)
notebooks/                    # SDK invocation guide
```

## Extending

- **Add a tool/capability** → write an `AgentMiddleware` and add it to the list in `src/agent.py`.
- **Add a model** → extend the `SupportedModel` literal in `src/context/context.py`.
- **Add a skill** → create `src/skills/<category>/<name>/SKILL.md` (use the `skill-creator` skill).
- **Tailor to a product** → pass `product` + `product_instructions` in the `Context`; keep the harness generic.

## Contributing

Issues and PRs are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

See [LICENSE](LICENSE).
