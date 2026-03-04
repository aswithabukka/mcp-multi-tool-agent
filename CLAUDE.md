# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Run Commands

```bash
make setup          # Create venv with uv, install deps, copy .env.example → .env
make run            # Start all services locally (Docker for Postgres + MCP servers + API)
make run-docker     # Full stack via Docker Compose (recommended)
make test           # pytest with coverage across servers + orchestrator + api
make eval           # Run 30-query evaluation benchmark (needs ANTHROPIC_API_KEY)
make demo           # Run 3 example workflows in mock mode
make lint           # Ruff check
make format         # Ruff fix + format
make clean          # Docker down, remove caches
```

### Running individual tests

```bash
pytest servers/tests/test_calendar_server.py -v          # Single test file
pytest orchestrator/tests/test_executor.py::test_execute_parallel_steps -v  # Single test
pytest servers/tests/ --cov=servers --cov-report=term-missing  # With coverage
```

All tests run with `MOCK_MODE=true` (set in each test file's `os.environ`). The `asyncio_mode = "auto"` pytest config means `@pytest.mark.asyncio` is automatic.

### Service ports

| Service | Port |
|---------|------|
| Calendar MCP Server | 8001 |
| Email MCP Server | 8002 |
| Slack MCP Server | 8003 |
| Database MCP Server | 8004 |
| FastAPI Orchestrator | 8000 |
| Next.js Frontend | 3000 |
| PostgreSQL | 5432 |

## Architecture

The system has 4 layers: **MCP Servers → LangGraph Orchestrator → FastAPI → Next.js Frontend**.

### LangGraph Pipeline (orchestrator/graph.py)

User queries flow through a 3-node StateGraph: **Planner → Executor → Synthesizer**, with conditional routing:

- Planner outputs `needs_clarification=true` → routes to **Clarify** node
- Executor has all tools fail → routes to **Fallback** node
- Otherwise → **Synthesizer** combines results

State is defined in `orchestrator/state.py` as `AgentState(TypedDict)` with fields for plan, tool_results, error_log, and session_context. LangGraph's `MemorySaver` checkpointer persists conversation across queries within a session.

### MCP Servers (servers/)

Each server uses `FastMCP` with Streamable HTTP transport. Every server has a dual-mode pattern:

```python
if MOCK_MODE:
    return load_mock_data("filename.json")  # From servers/mock_data/
else:
    return real_api_call()  # Google/Slack/PostgreSQL
```

`MOCK_MODE` is read from env in `servers/config.py`. Mock data in `servers/mock_data/` tells a coherent story about a fictional team working on a product launch.

### Executor Parallelism (orchestrator/agents/executor.py)

The executor groups plan steps by dependency level and runs independent steps concurrently via `asyncio.gather()`. Each tool call has a 10-second timeout and up to 2 retries. The executor continues on partial failures — the synthesizer works with whatever data succeeded.

### API Layer (api/)

`api/main.py` exposes REST endpoints (`POST /api/chat`, `GET /api/tools`, `GET /api/metrics`) and a WebSocket at `/api/chat/stream`. The WebSocket streams events: `plan`, `tool_start`, `tool_result`, `synthesis_chunk`, `done`.

In-memory metrics (tool call counts, latencies, error rates) are tracked in `_metrics` dict and served via `GET /api/metrics`.

## Key Safety Constraints

- **Database server**: SQL validation rejects INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE via regex. Only SELECT and WITH (CTE) queries pass.
- **Email server**: Only creates drafts (`draft_email`), never sends. The response always includes a safety note.
- **Slack server**: In mock mode, `post_message` simulates without posting.

## Code Conventions

- Python 3.11+, async/await everywhere, `structlog` for structured logging
- Ruff with line-length 100, rules: E, F, I, N, W
- Pydantic v2 models for all API request/response schemas (`api/models.py`)
- Agent prompts live in `orchestrator/prompts/` — planner uses JSON-only output format with few-shot examples, synthesizer uses source attribution emoji markers (📅📧💬🗄️)
- The Planner uses `temperature=0`, Synthesizer uses `temperature=0.3`
- Model selection: `PRIMARY_MODEL` env var (default `claude-sonnet-4-6`) for planning/synthesis

## Frontend (frontend/)

Next.js 14 with App Router, Tailwind CSS, Recharts. Three pages: Chat (`/`), Tool Explorer (`/tools`), Dashboard (`/dashboard`). API client in `frontend/lib/api.ts` wraps fetch and WebSocket.
