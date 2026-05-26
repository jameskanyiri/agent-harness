# Python LangGraph API server for the agent-harness graph.
#
# Mirrors the proven workpods-agent image (the sibling Python LangGraph
# project) rather than splotch-agent's JS image — agent-harness is Python
# (uv + pyproject.toml), so it needs the `langchain/langgraph-api` base, not
# `langgraphjs-api`. The base image already ships `uv` and a `/api`
# package with a `constraints.txt` that pins langgraph-api-compatible
# versions; we install this project's deps under those constraints.
#
# To bump: pick the latest `3.13-*` tag from
# https://hub.docker.com/r/langchain/langgraph-api/tags
FROM langchain/langgraph-api:3.13-wolfi

# Clean working directory for app code.
WORKDIR /app

# Copy the whole project (excludes governed by .dockerignore: .venv,
# .langgraph_api, .env, tests, notebooks, etc.).
ADD . /app

# Install agent-harness (and its deps) into the system Python, constrained
# by the base image's pins so we don't drift the langgraph-api runtime.
# Editable install puts the project root on sys.path so `from src...`
# imports in src/agent.py resolve.
RUN PYTHONDONTWRITEBYTECODE=1 uv pip install --system --no-cache-dir -c /api/constraints.txt -e .

# Declare the graph up-front via env so registration doesn't depend on the
# entrypoint locating langgraph.json on disk. LANGSERVE_GRAPHS wins over
# langgraph.json — keep this in sync with `graphs.agent`
# (`src/agent.py:agent`) in langgraph.json.
ENV LANGSERVE_GRAPHS='{"agent": "/app/src/agent.py:agent"}'

# Minimal API module structure expected by the base image framework.
RUN mkdir -p /api/langgraph_api /api/langgraph_runtime /api/langgraph_license && \
    touch /api/langgraph_api/__init__.py /api/langgraph_runtime/__init__.py /api/langgraph_license/__init__.py

# Install the API module shim (framework compatibility).
RUN PYTHONDONTWRITEBYTECODE=1 uv pip install --system --no-cache-dir --no-deps -e /api

# Drop pip/build tooling for a smaller, hardened image.
RUN pip uninstall -y pip setuptools wheel && \
    rm -rf /usr/local/lib/python*/site-packages/pip* /usr/local/lib/python*/site-packages/setuptools* /usr/local/lib/python*/site-packages/wheel* && \
    find /usr/local/bin -name "pip*" -delete || true && \
    rm -rf /usr/lib/python*/site-packages/pip* /usr/lib/python*/site-packages/setuptools* /usr/lib/python*/site-packages/wheel* && \
    find /usr/bin -name "pip*" -delete || true && \
    uv pip uninstall --system pip setuptools wheel || true && \
    rm /usr/bin/uv /usr/bin/uvx || true

EXPOSE 8000

# Start in /app so the LangGraph server resolves langgraph.json + `src`.
WORKDIR /app
