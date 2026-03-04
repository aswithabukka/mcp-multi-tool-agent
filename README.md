# AgentDesk — MCP-Native Multi-Tool Productivity Agent

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![MCP Protocol](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-purple.svg)](https://modelcontextprotocol.io)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-green.svg)](https://langchain-ai.github.io/langgraph/)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue.svg)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> A production-grade AI agent using **Model Context Protocol (MCP)** that connects to Google Calendar, Gmail, Slack, and PostgreSQL — orchestrating multi-step workflows like meeting prep, email drafting, and cross-tool data synthesis via LangGraph and FastMCP.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    AgentDesk Frontend                     │
│              (Next.js 14 / React Dashboard)              │
│         Chat interface + Tool explorer + Metrics          │
└──────────────────────┬──────────────────────────────────┘
                       │ REST / WebSocket
                       ▼
┌─────────────────────────────────────────────────────────┐
│                  Agent Orchestrator                       │
│                (FastAPI + LangGraph)                      │
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │   Planner    │→ │   Executor   │→ │  Synthesizer  │  │
│  │  (Claude)    │  │  (parallel)  │  │  (Claude)     │  │
│  └─────────────┘  └──────────────┘  └───────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │        MCP Client (langchain-mcp-adapters)        │   │
│  └──────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────┘
                       │ MCP Protocol (Streamable HTTP)
                       ▼
┌─────────────────────────────────────────────────────────┐
│                    MCP Server Layer                       │
│              (FastMCP / Python MCP SDK)                   │
│                                                          │
│  ┌──────────┐ ┌──────────┐ ┌────────┐ ┌─────────────┐  │
│  │ Calendar │ │  Email   │ │  Slack │ │  Database   │  │
│  │ :8001    │ │  :8002   │ │ :8003  │ │  :8004      │  │
│  └──────────┘ └──────────┘ └────────┘ └─────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Key Features

- **4 Custom MCP Servers** — Calendar, Email, Slack, Database — each with full tool/resource/prompt support via the official MCP Python SDK
- **Multi-Agent Orchestration** — LangGraph pipeline with Planner → Executor → Synthesizer agents and conditional routing (clarification, fallback)
- **Parallel Tool Execution** — Independent tool calls run concurrently via `asyncio.gather`, with retry logic and timeout handling
- **Real-time Streaming** — WebSocket-based response streaming shows the agent's thinking process
- **Observability Dashboard** — Tool call frequency, latency tracking, error rates, and recent call logs
- **Evaluation Framework** — 30-query benchmark suite measuring plan accuracy, tool coverage, and latency
- **Safety First** — Read-only database queries (no writes), draft-only emails (never sends), input validation
- **Mock Mode** — Full system runs without any external API credentials for zero-config demos
- **Session Memory** — LangGraph checkpointing preserves conversation context across queries

## Quick Start

### Option 1: Docker (recommended)
```bash
git clone https://github.com/yourusername/agentdesk.git
cd agentdesk
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
docker compose up --build
# Open http://localhost:3000
```

### Option 2: Local Development
```bash
git clone https://github.com/yourusername/agentdesk.git
cd agentdesk
make setup        # Creates venv, installs deps
# Edit .env with your API keys (or keep MOCK_MODE=true)
make run          # Starts all services
```

## Example Workflows

### 1. Meeting Preparation (Cross-tool)
```
User: "Prep me for my 2pm meeting with Sarah from Product"

Agent Plan:
→ Step 1: calendar.search_events("Sarah")          [parallel]
→ Step 2: email.search_emails("from:sarah")         [parallel]
→ Step 3: slack.search_messages("Sarah", days=7)    [parallel]
→ Step 4: Synthesize into meeting prep brief

📅 Your 2pm meeting: "Q2 Product Roadmap Review" with Sarah Chen, John Lee
📧 Recent emails: Sarah shared updated roadmap, open question on Feature X
💬 Slack: Design review complete, API dependency flagged in #engineering
📋 Talking points: Feature X timeline, design outcomes, API alignment
```

### 2. Data Analysis (Database + Analytics)
```
User: "How many meetings did our team have last month vs tasks completed?"

Agent Plan:
→ Step 1: database.query(meeting count for Feb)    [parallel]
→ Step 2: database.query(completed tasks for Feb)  [parallel]
→ Step 3: Compare and synthesize

Result: 35 meetings (22.5 hours) vs 12 completed tasks (42 story points)
2.9 meetings per task — consider blocking focus time on heavy meeting days.
```

### 3. Email Follow-Up
```
User: "Draft follow-ups for unreplied emails from this week"

Agent Plan:
→ Step 1: email.get_recent_emails(hours=168)
→ Step 2: Filter for unreplied threads
→ Step 3: email.draft_email() for each (drafts only, never sends)

Result: 3 drafts created — budget approval, design review feedback, vendor contract.
All saved as drafts in Gmail for review.
```

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| MCP Servers | `mcp` + `FastMCP` | Official Anthropic SDK, industry standard |
| Agent Orchestration | `langgraph` + `langchain-mcp-adapters` | Native MCP integration, stateful agents |
| LLM | Claude Sonnet 4.6 (primary) | Reasoning for planning/synthesis |
| API | FastAPI + uvicorn | Async, fast, WebSocket support |
| Frontend | Next.js 14 + Tailwind CSS | Modern React with App Router |
| Database | PostgreSQL + asyncpg | Production-standard, async |
| Containerization | Docker Compose | One-command setup |
| Testing | pytest + pytest-asyncio | 60+ test cases |
| Package Manager | uv | Modern Python tooling |

## Project Structure

```
agentdesk/
├── servers/                    # 4 MCP Servers
│   ├── calendar_server.py      # Google Calendar (port 8001)
│   ├── email_server.py         # Gmail (port 8002)
│   ├── slack_server.py         # Slack (port 8003)
│   ├── database_server.py      # PostgreSQL (port 8004)
│   ├── mock_data/              # Synthetic data for demos
│   └── tests/                  # Server unit tests
├── orchestrator/               # LangGraph Agent System
│   ├── graph.py                # StateGraph with conditional routing
│   ├── state.py                # Shared state schema
│   ├── mcp_client.py           # MCP client configuration
│   ├── agents/                 # Planner, Executor, Synthesizer
│   ├── prompts/                # Documented system prompts
│   └── tests/                  # Orchestrator tests
├── api/                        # FastAPI Backend
│   ├── main.py                 # REST + WebSocket endpoints
│   ├── models.py               # Pydantic schemas
│   ├── middleware.py            # Logging, CORS
│   └── websocket.py            # Streaming handler
├── frontend/                   # Next.js 14 Dashboard
│   ├── app/                    # Chat, Tools, Dashboard pages
│   ├── components/             # Reusable UI components
│   └── lib/                    # API client
├── scripts/
│   ├── eval.py                 # 30-query evaluation benchmark
│   └── demo.py                 # Demo workflow runner
├── docs/
│   ├── ARCHITECTURE.md         # Detailed architecture
│   ├── DESIGN_TRADEOFFS.md     # Design decisions & alternatives
│   └── PROMPT_ENGINEERING.md   # Prompt design documentation
├── docker-compose.yml          # One-command deployment
├── Dockerfile                  # Multi-service container
├── Makefile                    # Developer commands
└── pyproject.toml              # Python dependencies
```

## Evaluation

The evaluation framework benchmarks the agent's planning accuracy across 30 queries:

```bash
ANTHROPIC_API_KEY=your-key python scripts/eval.py
```

Metrics tracked:
- **Plan Accuracy (F1)** — did the agent select the right tools?
- **Tool Coverage** — were all necessary tools included?
- **Latency** — end-to-end response time per query
- **Category Breakdown** — accuracy by query type (calendar, email, slack, database, cross-tool)

## Testing

```bash
make test              # Run all tests with coverage
pytest -v              # Verbose output
pytest servers/tests/  # Server tests only
pytest orchestrator/tests/  # Orchestrator tests only
```

## MCP Design Decisions

**Why MCP over direct API calls?**

| Aspect | Direct API | MCP Protocol |
|--------|-----------|--------------|
| Tool Discovery | Hardcoded | Dynamic — agent discovers tools at runtime |
| Adding New Tools | Code change + deploy | Deploy new MCP server, agent auto-discovers |
| Interoperability | Custom per-service | Standard protocol — works with any MCP client |
| Safety | Manual per-integration | Built into protocol (permissions, scoping) |
| Industry Adoption | Fragmented | Anthropic, OpenAI, Google, Microsoft |

MCP separates tool implementation from agent logic. The agent doesn't need to know how to call Google Calendar — it just calls `calendar_search_events` through the MCP protocol. This makes the system modular, extensible, and aligned with the direction the industry is heading.

See [docs/DESIGN_TRADEOFFS.md](docs/DESIGN_TRADEOFFS.md) for more.

## Future Enhancements

- **Multi-model routing** — Use cheaper models for simple queries, reasoning models for complex planning
- **RAG over meeting notes** — Semantic search with pgvector
- **Voice interface** — Speech-to-text input, text-to-speech output
- **Custom MCP server marketplace** — Plug in Jira, Notion, GitHub, etc.
- **Persistent memory** — Long-term user preferences and context
- **OpenTelemetry tracing** — Distributed traces across all MCP servers

## License

MIT

---

Built by Aswitha Bukka
