"""
Planner Agent — Decomposes user queries into structured execution plans.

Uses the primary (reasoning-heavy) model for planning.
"""

import json
import os
import time

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from orchestrator.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT


def _get_planner_llm():
    model = os.getenv("PRIMARY_MODEL", "claude-sonnet-4-6")
    return ChatAnthropic(model=model, temperature=0, max_tokens=2048)


async def run_planner(user_query: str, tool_descriptions: str) -> dict:
    """
    Decompose a user query into a structured execution plan.

    Args:
        user_query: The user's natural language query
        tool_descriptions: Formatted string of available MCP tools

    Returns:
        dict with either:
        - "plan": list of steps to execute
        - "clarification_needed": True + "question" if ambiguous
    """
    start = time.time()
    llm = _get_planner_llm()

    system = PLANNER_SYSTEM_PROMPT.format(tool_descriptions=tool_descriptions)
    messages = [
        SystemMessage(content=system),
        HumanMessage(content=user_query),
    ]

    response = await llm.ainvoke(messages)
    content = response.content.strip()

    # Parse JSON response
    # Strip markdown code fences if present
    if content.startswith("```"):
        content = content.split("\n", 1)[1] if "\n" in content else content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

    parsed = json.loads(content)
    latency_ms = int((time.time() - start) * 1000)

    if isinstance(parsed, dict) and parsed.get("clarification_needed"):
        return {
            "clarification_needed": True,
            "question": parsed.get("question", "Could you clarify your request?"),
            "latency_ms": latency_ms,
        }

    if isinstance(parsed, list):
        return {
            "plan": parsed,
            "latency_ms": latency_ms,
        }

    return {
        "plan": [parsed] if isinstance(parsed, dict) else [],
        "latency_ms": latency_ms,
    }
