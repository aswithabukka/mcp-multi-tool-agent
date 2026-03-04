"""
Main LangGraph StateGraph — the AgentDesk orchestration pipeline.

Planner → Executor → Synthesizer with conditional routing:
- If planner needs clarification → route to clarification node
- If executor encounters all errors → route to fallback node
- Otherwise → synthesize results
"""

import structlog
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from orchestrator.agents.executor import run_executor
from orchestrator.agents.planner import run_planner
from orchestrator.agents.synthesizer import run_synthesizer
from orchestrator.mcp_client import get_mcp_tools, get_tool_descriptions_str
from orchestrator.state import AgentState

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# Graph Nodes
# ---------------------------------------------------------------------------


async def planner_node(state: AgentState) -> dict:
    """Decompose user query into an execution plan."""
    logger.info("planner_start", query=state["user_query"])

    tool_desc = await get_tool_descriptions_str()
    result = await run_planner(state["user_query"], tool_desc)

    if result.get("clarification_needed"):
        return {
            "needs_clarification": True,
            "clarification_question": result["question"],
            "tool_call_log": [
                {
                    "node": "planner",
                    "latency_ms": result.get("latency_ms", 0),
                    "status": "clarification_needed",
                }
            ],
        }

    plan = result.get("plan", [])
    logger.info("planner_done", steps=len(plan), latency_ms=result.get("latency_ms", 0))

    return {
        "plan": plan,
        "needs_clarification": False,
        "tool_call_log": [
            {
                "node": "planner",
                "steps": len(plan),
                "latency_ms": result.get("latency_ms", 0),
                "status": "success",
            }
        ],
    }


async def executor_node(state: AgentState) -> dict:
    """Execute the plan by calling MCP tools."""
    plan = state.get("plan", [])
    logger.info("executor_start", steps=len(plan))

    tools = await get_mcp_tools()
    result = await run_executor(plan, tools)

    tool_results = result["results"]
    errors = [r for r in tool_results if r["status"] == "error"]

    log_entries = [
        {
            "node": "executor",
            "tool": r["tool"],
            "status": r["status"],
            "latency_ms": r.get("latency_ms", 0),
            "error": r.get("error"),
        }
        for r in tool_results
    ]

    error_msgs = [r.get("error", "Unknown error") for r in errors]

    logger.info(
        "executor_done",
        total_latency_ms=result["total_latency_ms"],
        success_count=len(tool_results) - len(errors),
        error_count=len(errors),
    )

    return {
        "tool_results": tool_results,
        "tool_call_log": state.get("tool_call_log", []) + log_entries,
        "error_log": error_msgs,
    }


async def synthesizer_node(state: AgentState) -> dict:
    """Combine tool results into a final response."""
    logger.info("synthesizer_start")

    result = await run_synthesizer(state["user_query"], state["tool_results"])

    # Update session context for follow-up queries
    context_entry = {
        "query": state["user_query"],
        "plan_steps": len(state.get("plan", [])),
        "response_preview": result["response"][:200],
    }
    session_context = state.get("session_context", [])[-4:]  # Keep last 5
    session_context.append(context_entry)

    logger.info("synthesizer_done", latency_ms=result["latency_ms"])

    return {
        "final_response": result["response"],
        "session_context": session_context,
        "tool_call_log": state.get("tool_call_log", [])
        + [
            {
                "node": "synthesizer",
                "latency_ms": result["latency_ms"],
                "status": "success",
            }
        ],
    }


async def clarification_node(state: AgentState) -> dict:
    """Return a clarification question to the user."""
    question = state.get("clarification_question", "Could you provide more details?")
    return {
        "final_response": f"I need a bit more information to help you:\n\n{question}",
    }


async def fallback_node(state: AgentState) -> dict:
    """Handle cases where all tool calls failed."""
    errors = state.get("error_log", [])
    error_summary = "\n".join(f"- {e}" for e in errors[:5])

    return {
        "final_response": (
            "I encountered errors while trying to fulfill your request. "
            "Here's what went wrong:\n\n"
            f"{error_summary}\n\n"
            "Please try again, or rephrase your request. "
            "If the issue persists, check that the required services are running."
        ),
    }


# ---------------------------------------------------------------------------
# Routing Functions
# ---------------------------------------------------------------------------


def route_after_planning(state: AgentState) -> str:
    """Route based on planner output."""
    if state.get("needs_clarification"):
        return "clarify"
    return "execute"


def route_after_execution(state: AgentState) -> str:
    """Route based on executor results."""
    tool_results = state.get("tool_results", [])
    if not tool_results:
        return "fallback"

    # If ALL tools failed, go to fallback
    all_failed = all(r.get("status") == "error" for r in tool_results)
    if all_failed:
        return "fallback"

    return "synthesize"


# ---------------------------------------------------------------------------
# Build Graph
# ---------------------------------------------------------------------------


def build_graph() -> StateGraph:
    """Build and compile the AgentDesk LangGraph."""
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("planner", planner_node)
    graph.add_node("executor", executor_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("clarify", clarification_node)
    graph.add_node("fallback", fallback_node)

    # Set entry point
    graph.set_entry_point("planner")

    # Conditional routing from planner
    graph.add_conditional_edges(
        "planner",
        route_after_planning,
        {
            "execute": "executor",
            "clarify": "clarify",
        },
    )

    # Conditional routing from executor
    graph.add_conditional_edges(
        "executor",
        route_after_execution,
        {
            "synthesize": "synthesizer",
            "fallback": "fallback",
        },
    )

    # Terminal edges
    graph.add_edge("synthesizer", END)
    graph.add_edge("clarify", END)
    graph.add_edge("fallback", END)

    # Compile with memory checkpointing for conversation persistence
    memory = MemorySaver()
    return graph.compile(checkpointer=memory)


# Singleton compiled graph
_graph = None


def get_graph():
    """Get or create the compiled graph (singleton)."""
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph
