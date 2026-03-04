# AgentDesk Architecture

## System Overview

AgentDesk is a multi-agent system that uses the Model Context Protocol (MCP) to connect an AI orchestrator to external productivity tools. The system follows a layered architecture with clear separation between tool servers, agent logic, and the API/UI layer.

## Data Flow

```
User Query
    │
    ▼
┌─────────┐     ┌──────────┐     ┌─────────────┐
│ Planner │ ──→ │ Executor │ ──→ │ Synthesizer │ ──→ Response
│ (LLM)   │     │ (Tools)  │     │ (LLM)       │
└─────────┘     └──────────┘     └─────────────┘
    │               │
    │  clarification │  all tools failed
    ▼               ▼
┌──────────┐   ┌──────────┐
│ Clarify  │   │ Fallback │
└──────────┘   └──────────┘
```

1. **User sends a natural language query** via REST or WebSocket
2. **Planner** (Claude) decomposes the query into a structured plan of tool calls
3. **Executor** runs the plan — independent steps execute in parallel via `asyncio.gather`
4. **Synthesizer** (Claude) combines raw tool results into a coherent, actionable response
5. **Response** is streamed back to the user with source attribution

## MCP Server Design

Each MCP server is a standalone process exposing tools and resources:

```
MCP Server (FastMCP)
├── Tools: Functions the agent can call
│   ├── get_upcoming_events(days: int)
│   ├── search_events(query: str)
│   └── ...
├── Resources: Static data the agent can read
│   ├── calendar://today
│   └── calendar://week
└── Transport: Streamable HTTP on dedicated port
```

### Why Streamable HTTP (not stdio)?

- **Multi-client support** — multiple agents can connect to the same server
- **Docker-friendly** — servers are independent containers
- **Health checks** — HTTP endpoints enable monitoring
- **Scalability** — servers can be load-balanced independently

## State Management

LangGraph's `StateGraph` manages shared state across the pipeline:

```python
class AgentState(TypedDict):
    messages: list            # Conversation history
    user_query: str           # Original query
    plan: list[dict]          # Planner output
    tool_results: list[dict]  # Executor output
    final_response: str       # Synthesizer output
    tool_call_log: list[dict] # Observability data
    error_log: list[str]      # Error tracking
    session_context: list     # Memory for follow-ups
```

State is checkpointed via `MemorySaver` for conversation persistence across queries within a session.

## Error Handling Strategy

```
Tool Call
    │
    ├── Success → Record result
    │
    ├── Timeout (10s) → Retry (max 2)
    │       │
    │       ├── Retry succeeds → Record result
    │       └── Retry exhausted → Record error, continue
    │
    └── Exception → Retry (max 2)
            │
            ├── Retry succeeds → Record result
            └── Retry exhausted → Record error, continue

After all steps:
    ├── All succeeded → Synthesize
    ├── Some failed → Synthesize (with partial results)
    └── All failed → Fallback error message
```

## Security Model

| Layer | Protection |
|-------|-----------|
| Database Server | SQL validation — only SELECT/WITH allowed |
| Email Server | Draft-only — never sends emails |
| Slack Server | Mock mode prevents real posts in dev |
| API | CORS, request logging, correlation IDs |
| MCP Transport | HTTP — can add auth headers as needed |
