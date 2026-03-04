"""WebSocket handler for streaming agent responses."""

import json

import structlog
from fastapi import WebSocket, WebSocketDisconnect

from orchestrator.agents.synthesizer import run_synthesizer_streaming
from orchestrator.agents.executor import run_executor
from orchestrator.agents.planner import run_planner
from orchestrator.mcp_client import get_mcp_tools, get_tool_descriptions_str

logger = structlog.get_logger()


async def handle_chat_stream(websocket: WebSocket):
    """
    Handle a streaming chat session over WebSocket.

    Protocol:
    Client sends: {"message": "user query", "session_id": "..."}
    Server sends events:
      {"type": "plan", "data": [...]}          — execution plan
      {"type": "tool_start", "data": {...}}    — tool call starting
      {"type": "tool_result", "data": {...}}   — tool call result
      {"type": "synthesis_chunk", "data": "..."}  — streaming response chunk
      {"type": "done", "data": {...}}          — final summary
      {"type": "error", "data": "..."}         — error message
    """
    await websocket.accept()

    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            message = data.get("message", "")

            if not message:
                await websocket.send_json({"type": "error", "data": "Empty message"})
                continue

            try:
                # Step 1: Plan
                tool_desc = await get_tool_descriptions_str()
                plan_result = await run_planner(message, tool_desc)

                if plan_result.get("clarification_needed"):
                    await websocket.send_json({
                        "type": "clarification",
                        "data": plan_result["question"],
                    })
                    continue

                plan = plan_result.get("plan", [])
                await websocket.send_json({"type": "plan", "data": plan})

                # Step 2: Execute
                tools = await get_mcp_tools()

                # Send tool_start for each step
                for step in plan:
                    if step.get("tool") != "synthesize":
                        await websocket.send_json({
                            "type": "tool_start",
                            "data": {
                                "step": step["step"],
                                "tool": step["tool"],
                                "description": step.get("description", ""),
                            },
                        })

                exec_result = await run_executor(plan, tools)

                # Send individual results
                for result in exec_result["results"]:
                    await websocket.send_json({
                        "type": "tool_result",
                        "data": {
                            "step": result["step"],
                            "tool": result["tool"],
                            "status": result["status"],
                            "latency_ms": result.get("latency_ms", 0),
                        },
                    })

                # Step 3: Stream synthesis
                all_failed = all(
                    r.get("status") == "error" for r in exec_result["results"]
                )
                if all_failed:
                    await websocket.send_json({
                        "type": "error",
                        "data": "All tool calls failed. Please check that MCP servers are running.",
                    })
                    continue

                async for chunk in run_synthesizer_streaming(message, exec_result["results"]):
                    await websocket.send_json({"type": "synthesis_chunk", "data": chunk})

                await websocket.send_json({
                    "type": "done",
                    "data": {
                        "tool_calls": len(exec_result["results"]),
                        "total_latency_ms": exec_result["total_latency_ms"],
                    },
                })

            except Exception as e:
                logger.error("websocket_processing_error", error=str(e))
                await websocket.send_json({"type": "error", "data": str(e)})

    except WebSocketDisconnect:
        logger.info("websocket_disconnected")
    except Exception as e:
        logger.error("websocket_error", error=str(e))
