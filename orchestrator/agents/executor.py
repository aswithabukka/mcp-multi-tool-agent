"""
Executor Agent — Calls MCP tools according to the plan.

Features:
- Parallel execution for independent steps
- Error handling with retry logic (max 2 retries)
- Timeout handling (10s per tool call)
- Latency tracking for observability
"""

import asyncio
import time
import structlog

logger = structlog.get_logger()

MAX_RETRIES = 2
TOOL_TIMEOUT_SECONDS = 10


async def _call_tool(tools: list, tool_name: str, params: dict, step_num: int) -> dict:
    """Call a single MCP tool with retry and timeout handling."""
    # Find the matching tool
    tool = None
    for t in tools:
        if t.name == tool_name:
            tool = t
            break

    if tool is None:
        return {
            "step": step_num,
            "tool": tool_name,
            "status": "error",
            "error": f"Tool '{tool_name}' not found",
            "latency_ms": 0,
        }

    last_error = None
    for attempt in range(MAX_RETRIES + 1):
        start = time.time()
        try:
            result = await asyncio.wait_for(
                tool.ainvoke(params),
                timeout=TOOL_TIMEOUT_SECONDS,
            )
            latency_ms = int((time.time() - start) * 1000)
            logger.info(
                "tool_call_success",
                tool=tool_name,
                step=step_num,
                attempt=attempt + 1,
                latency_ms=latency_ms,
            )
            return {
                "step": step_num,
                "tool": tool_name,
                "status": "success",
                "result": result,
                "latency_ms": latency_ms,
            }
        except asyncio.TimeoutError:
            last_error = f"Timeout after {TOOL_TIMEOUT_SECONDS}s"
            logger.warning("tool_call_timeout", tool=tool_name, step=step_num, attempt=attempt + 1)
        except Exception as e:
            last_error = str(e)
            logger.warning(
                "tool_call_error",
                tool=tool_name,
                step=step_num,
                attempt=attempt + 1,
                error=str(e),
            )

    latency_ms = int((time.time() - start) * 1000)
    return {
        "step": step_num,
        "tool": tool_name,
        "status": "error",
        "error": f"Failed after {MAX_RETRIES + 1} attempts: {last_error}",
        "latency_ms": latency_ms,
    }


async def run_executor(plan: list[dict], tools: list) -> dict:
    """
    Execute a plan by calling MCP tools.

    Steps with no dependencies run in parallel. Steps with dependencies
    wait for their prerequisites to complete.

    Args:
        plan: List of plan steps from the Planner
        tools: List of MCP tools from the client

    Returns:
        dict with "results" (list of per-step results) and "total_latency_ms"
    """
    start = time.time()
    results = {}
    completed_steps = set()

    # Separate synthesis step from tool steps
    tool_steps = [s for s in plan if s.get("tool") != "synthesize"]
    synth_step = next((s for s in plan if s.get("tool") == "synthesize"), None)

    # Group steps by dependency level for parallel execution
    remaining = list(tool_steps)
    while remaining:
        # Find steps whose dependencies are all satisfied
        ready = []
        still_waiting = []
        for step in remaining:
            deps = step.get("depends_on", [])
            if all(d in completed_steps for d in deps):
                ready.append(step)
            else:
                still_waiting.append(step)

        if not ready:
            # No steps can proceed — dependency deadlock
            logger.error("executor_deadlock", remaining_steps=[s["step"] for s in remaining])
            for step in remaining:
                results[step["step"]] = {
                    "step": step["step"],
                    "tool": step["tool"],
                    "status": "error",
                    "error": "Dependency deadlock — prerequisites never completed",
                    "latency_ms": 0,
                }
            break

        # Execute ready steps in parallel
        tasks = [
            _call_tool(tools, step["tool"], step.get("params", {}), step["step"])
            for step in ready
        ]
        batch_results = await asyncio.gather(*tasks)

        for result in batch_results:
            step_num = result["step"]
            results[step_num] = result
            completed_steps.add(step_num)

        remaining = still_waiting

    total_latency_ms = int((time.time() - start) * 1000)

    # Build ordered results list
    ordered = [results[s["step"]] for s in tool_steps if s["step"] in results]

    return {
        "results": ordered,
        "total_latency_ms": total_latency_ms,
        "all_succeeded": all(r["status"] == "success" for r in ordered),
        "error_count": sum(1 for r in ordered if r["status"] == "error"),
    }
