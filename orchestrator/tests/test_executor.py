"""Tests for the Executor agent."""

import asyncio
import pytest

from orchestrator.agents.executor import run_executor, _call_tool


class MockTool:
    """Mock tool for testing the executor."""

    def __init__(self, name: str, result=None, should_fail=False, delay=0):
        self.name = name
        self._result = result or {"data": f"result from {name}"}
        self._should_fail = should_fail
        self._delay = delay

    async def ainvoke(self, params):
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._should_fail:
            raise RuntimeError(f"Tool {self.name} failed")
        return self._result


@pytest.mark.asyncio
async def test_execute_single_step():
    """Should execute a single tool call successfully."""
    tools = [MockTool("calendar_search_events", result={"events": []})]
    plan = [
        {"step": 1, "tool": "calendar_search_events", "params": {"query": "Sarah"}, "depends_on": []},
    ]
    result = await run_executor(plan, tools)
    assert len(result["results"]) == 1
    assert result["results"][0]["status"] == "success"
    assert result["all_succeeded"] is True


@pytest.mark.asyncio
async def test_execute_parallel_steps():
    """Should execute independent steps in parallel."""
    tools = [
        MockTool("calendar_search_events"),
        MockTool("email_search_emails"),
        MockTool("slack_search_messages"),
    ]
    plan = [
        {"step": 1, "tool": "calendar_search_events", "params": {}, "depends_on": []},
        {"step": 2, "tool": "email_search_emails", "params": {}, "depends_on": []},
        {"step": 3, "tool": "slack_search_messages", "params": {}, "depends_on": []},
    ]
    result = await run_executor(plan, tools)
    assert len(result["results"]) == 3
    assert result["all_succeeded"] is True
    assert result["error_count"] == 0


@pytest.mark.asyncio
async def test_execute_with_dependencies():
    """Should respect step dependencies."""
    tools = [
        MockTool("step_a"),
        MockTool("step_b"),
    ]
    plan = [
        {"step": 1, "tool": "step_a", "params": {}, "depends_on": []},
        {"step": 2, "tool": "step_b", "params": {}, "depends_on": [1]},
    ]
    result = await run_executor(plan, tools)
    assert len(result["results"]) == 2
    assert result["all_succeeded"] is True


@pytest.mark.asyncio
async def test_execute_with_error():
    """Should handle tool failures gracefully."""
    tools = [
        MockTool("working_tool"),
        MockTool("broken_tool", should_fail=True),
    ]
    plan = [
        {"step": 1, "tool": "working_tool", "params": {}, "depends_on": []},
        {"step": 2, "tool": "broken_tool", "params": {}, "depends_on": []},
    ]
    result = await run_executor(plan, tools)
    assert len(result["results"]) == 2
    assert result["results"][0]["status"] == "success"
    assert result["results"][1]["status"] == "error"
    assert result["error_count"] == 1
    assert result["all_succeeded"] is False


@pytest.mark.asyncio
async def test_execute_tool_not_found():
    """Should return error when tool doesn't exist."""
    tools = [MockTool("existing_tool")]
    plan = [
        {"step": 1, "tool": "nonexistent_tool", "params": {}, "depends_on": []},
    ]
    result = await run_executor(plan, tools)
    assert result["results"][0]["status"] == "error"
    assert "not found" in result["results"][0]["error"]


@pytest.mark.asyncio
async def test_execute_filters_synthesize_step():
    """Should skip the synthesize step (handled separately)."""
    tools = [MockTool("calendar_search_events")]
    plan = [
        {"step": 1, "tool": "calendar_search_events", "params": {}, "depends_on": []},
        {"step": 2, "tool": "synthesize", "params": {}, "depends_on": [1]},
    ]
    result = await run_executor(plan, tools)
    assert len(result["results"]) == 1  # Only the non-synthesize step


@pytest.mark.asyncio
async def test_execute_latency_tracking():
    """Should track latency for each tool call."""
    tools = [MockTool("fast_tool")]
    plan = [
        {"step": 1, "tool": "fast_tool", "params": {}, "depends_on": []},
    ]
    result = await run_executor(plan, tools)
    assert result["results"][0]["latency_ms"] >= 0
    assert result["total_latency_ms"] >= 0
