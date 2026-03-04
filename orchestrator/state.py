"""
LangGraph State Schema for AgentDesk.

Defines the shared state that flows through the Planner → Executor → Synthesizer pipeline.
"""

from typing import Annotated, Any

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class AgentState(TypedDict):
    """State shared across all nodes in the agent graph."""

    # Conversation messages (accumulated with add_messages)
    messages: Annotated[list, add_messages]

    # User's original natural language query
    user_query: str

    # Planner output — structured plan with tool calls
    plan: list[dict]

    # Executor output — raw results from each tool call
    tool_results: list[dict]

    # Synthesizer output — final response text
    final_response: str

    # Observability — log of every tool call with latency
    tool_call_log: list[dict]

    # Track errors for routing decisions
    error_log: list[str]

    # Whether clarification is needed
    needs_clarification: bool

    # Clarification question (if any)
    clarification_question: str

    # Session memory — recent context for follow-up queries
    session_context: list[dict]
