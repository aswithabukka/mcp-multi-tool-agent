"""
AgentDesk FastAPI Backend

Exposes REST + WebSocket endpoints for the agent orchestrator.
"""

import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager

import httpx
import structlog
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from api.middleware import RequestLoggingMiddleware
from api.models import (
    ChatRequest,
    ChatResponse,
    HealthStatus,
    MetricsResponse,
    ToolInfo,
)
from api.websocket import handle_chat_stream
from orchestrator.graph import get_graph
from orchestrator.mcp_client import MCP_SERVERS, get_tools_list

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# In-memory metrics store
# ---------------------------------------------------------------------------

_metrics = {
    "total_queries": 0,
    "total_tool_calls": 0,
    "total_latency_ms": 0,
    "error_count": 0,
    "tool_call_counts": defaultdict(int),
    "recent_calls": [],  # Last 100 calls
}


def _record_metrics(tool_call_log: list[dict]):
    """Update in-memory metrics from a query's tool call log."""
    for entry in tool_call_log:
        if entry.get("node") == "executor" or entry.get("tool"):
            tool = entry.get("tool", entry.get("node", "unknown"))
            _metrics["total_tool_calls"] += 1
            _metrics["tool_call_counts"][tool] += 1
            _metrics["total_latency_ms"] += entry.get("latency_ms", 0)
            if entry.get("status") == "error":
                _metrics["error_count"] += 1
            _metrics["recent_calls"].append(entry)
            # Keep only last 100
            if len(_metrics["recent_calls"]) > 100:
                _metrics["recent_calls"] = _metrics["recent_calls"][-100:]


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("agentdesk_starting")
    # Pre-build the graph on startup
    get_graph()
    logger.info("agentdesk_ready")
    yield
    logger.info("agentdesk_shutdown")


app = FastAPI(
    title="AgentDesk",
    description="MCP-Native Multi-Tool Productivity Agent",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging
app.add_middleware(RequestLoggingMiddleware)


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a user message and get the agent's response."""
    _metrics["total_queries"] += 1
    graph = get_graph()

    initial_state = {
        "messages": [],
        "user_query": request.message,
        "plan": [],
        "tool_results": [],
        "final_response": "",
        "tool_call_log": [],
        "error_log": [],
        "needs_clarification": False,
        "clarification_question": "",
        "session_context": [],
    }

    config = {"configurable": {"thread_id": request.session_id}}
    result = await graph.ainvoke(initial_state, config=config)

    _record_metrics(result.get("tool_call_log", []))

    return ChatResponse(
        response=result.get("final_response", "No response generated."),
        plan=[
            {"step": s.get("step", i), "tool": s.get("tool", ""), "params": s.get("params", {}),
             "depends_on": s.get("depends_on", []), "description": s.get("description", "")}
            for i, s in enumerate(result.get("plan", []))
        ],
        tool_results=[
            {"step": r.get("step", 0), "tool": r.get("tool", ""), "status": r.get("status", ""),
             "latency_ms": r.get("latency_ms", 0), "error": r.get("error")}
            for r in result.get("tool_results", [])
        ],
        tool_call_log=result.get("tool_call_log", []),
        session_id=request.session_id,
    )


@app.get("/api/chat/history")
async def chat_history(session_id: str = "default"):
    """Get conversation history for a session."""
    graph = get_graph()
    config = {"configurable": {"thread_id": session_id}}
    try:
        state = await graph.aget_state(config)
        context = state.values.get("session_context", []) if state.values else []
        return {"session_id": session_id, "history": context}
    except Exception:
        return {"session_id": session_id, "history": []}


@app.get("/api/tools", response_model=list[ToolInfo])
async def list_tools():
    """List all available MCP tools (discovered dynamically)."""
    try:
        tools = await get_tools_list()
        return [ToolInfo(**t) for t in tools]
    except Exception as e:
        logger.error("tools_list_error", error=str(e))
        return []


@app.get("/api/tools/health", response_model=list[HealthStatus])
async def tools_health():
    """Health check for each MCP server."""
    results = []
    async with httpx.AsyncClient(timeout=5.0) as http:
        for name, config in MCP_SERVERS.items():
            url = config["url"]
            start = time.time()
            try:
                resp = await http.get(url)
                latency_ms = int((time.time() - start) * 1000)
                results.append(HealthStatus(
                    server=name,
                    url=url,
                    status="healthy" if resp.status_code < 500 else "unhealthy",
                    latency_ms=latency_ms,
                ))
            except Exception as e:
                results.append(HealthStatus(
                    server=name,
                    url=url,
                    status="unhealthy",
                    error=str(e),
                ))
    return results


@app.get("/api/metrics", response_model=MetricsResponse)
async def get_metrics():
    """Get tool call counts, latencies, and error rates."""
    total = _metrics["total_tool_calls"]
    return MetricsResponse(
        total_queries=_metrics["total_queries"],
        total_tool_calls=total,
        avg_latency_ms=(_metrics["total_latency_ms"] / total) if total > 0 else 0.0,
        error_rate=(_metrics["error_count"] / total) if total > 0 else 0.0,
        tool_call_counts=dict(_metrics["tool_call_counts"]),
        recent_calls=_metrics["recent_calls"][-20:],
    )


@app.get("/api/health")
async def health():
    """API health check."""
    return {"status": "healthy", "service": "agentdesk"}


# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------


@app.websocket("/api/chat/stream")
async def chat_stream(websocket: WebSocket):
    """WebSocket for streaming agent responses."""
    await handle_chat_stream(websocket)
