"""
Synthesizer Agent — Combines tool results into coherent, actionable responses.

Uses the primary model for high-quality synthesis.
Cites sources, highlights action items, and formats output clearly.
"""

import json
import os
import time

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from orchestrator.prompts.synthesizer_prompt import SYNTHESIZER_SYSTEM_PROMPT


def _get_synth_llm():
    model = os.getenv("PRIMARY_MODEL", "claude-sonnet-4-6")
    return ChatAnthropic(model=model, temperature=0.3, max_tokens=2048)


def _format_tool_results(results: list[dict]) -> str:
    """Format tool results into a string for the synthesizer prompt."""
    sections = []
    for r in results:
        tool = r.get("tool", "unknown")
        status = r.get("status", "unknown")

        if status == "error":
            sections.append(f"[{tool}] ERROR: {r.get('error', 'Unknown error')}")
            continue

        result_data = r.get("result", "No data")
        # Handle both string and dict results
        if isinstance(result_data, (dict, list)):
            result_str = json.dumps(result_data, indent=2, default=str)
        else:
            result_str = str(result_data)

        # Truncate very long results
        if len(result_str) > 3000:
            result_str = result_str[:3000] + "\n... [truncated]"

        sections.append(f"[{tool}] (latency: {r.get('latency_ms', '?')}ms)\n{result_str}")

    return "\n\n---\n\n".join(sections)


async def run_synthesizer(user_query: str, tool_results: list[dict]) -> dict:
    """
    Combine tool results into a final response for the user.

    Args:
        user_query: The original user query
        tool_results: List of results from the Executor

    Returns:
        dict with "response" (formatted string) and "latency_ms"
    """
    start = time.time()
    llm = _get_synth_llm()

    formatted_results = _format_tool_results(tool_results)

    messages = [
        SystemMessage(content=SYNTHESIZER_SYSTEM_PROMPT),
        HumanMessage(content=f"""User Query: {user_query}

Tool Results:
{formatted_results}

Please synthesize these results into a clear, actionable response."""),
    ]

    response = await llm.ainvoke(messages)
    latency_ms = int((time.time() - start) * 1000)

    return {
        "response": response.content,
        "latency_ms": latency_ms,
    }


async def run_synthesizer_streaming(user_query: str, tool_results: list[dict]):
    """
    Stream the synthesized response token by token.

    Yields:
        str chunks of the response
    """
    llm = _get_synth_llm()
    formatted_results = _format_tool_results(tool_results)

    messages = [
        SystemMessage(content=SYNTHESIZER_SYSTEM_PROMPT),
        HumanMessage(content=f"""User Query: {user_query}

Tool Results:
{formatted_results}

Please synthesize these results into a clear, actionable response."""),
    ]

    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
