"""
AgentDesk Demo Script

Runs 3 example workflows in mock mode and prints results.
This is what you'll use for demo recordings and portfolio screenshots.

Usage:
    MOCK_MODE=true python scripts/demo.py
"""

import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("MOCK_MODE", "true")

from orchestrator.agents.planner import run_planner
from orchestrator.agents.executor import run_executor
from orchestrator.agents.synthesizer import run_synthesizer

# Static tool descriptions for demo (avoids needing live MCP servers)
TOOL_DESCRIPTIONS = """- calendar_get_upcoming_events: Get upcoming calendar events for the next N days
- calendar_search_events: Search calendar events by keyword
- calendar_create_event: Create a new calendar event
- calendar_get_free_slots: Find available time slots on a given day
- email_search_emails: Search inbox using Gmail query syntax
- email_get_recent_emails: Get emails received in the last N hours
- email_draft_email: Create an email draft (does NOT send)
- email_get_thread: Get full email thread/conversation
- slack_search_messages: Search Slack messages by keyword
- slack_get_channel_history: Get recent messages from a Slack channel
- slack_list_channels: List all accessible Slack channels
- database_query: Execute a read-only SQL query (SELECT only)
- database_list_tables: List all tables in the database
- database_get_table_schema: Get column names, types, constraints for a table"""

DEMO_QUERIES = [
    {
        "name": "Meeting Preparation",
        "query": "Prep me for my 2pm meeting with Sarah from Product",
        "description": "Cross-tool query: Calendar + Email + Slack",
    },
    {
        "name": "Data Analysis",
        "query": "How many meetings did our team have last month vs tasks completed?",
        "description": "Cross-tool query: Database (meetings + tasks)",
    },
    {
        "name": "Email Follow-Up",
        "query": "What unreplied emails do I have from this week?",
        "description": "Single-tool query: Email search",
    },
]


def print_section(title: str, char: str = "="):
    width = 60
    print()
    print(char * width)
    print(f" {title}")
    print(char * width)


async def run_demo_workflow(name: str, query: str, description: str):
    """Run a single demo workflow."""
    print_section(f"Workflow: {name}", "=")
    print(f"  Query: {query}")
    print(f"  Type:  {description}")
    print()

    # Step 1: Plan
    print("Step 1: Planning...")
    plan_result = await run_planner(query, TOOL_DESCRIPTIONS)

    if plan_result.get("clarification_needed"):
        print(f"  Agent needs clarification: {plan_result['question']}")
        return

    plan = plan_result.get("plan", [])
    print(f"  Generated {len(plan)} steps (planned in {plan_result.get('latency_ms', '?')}ms)")
    for step in plan:
        deps = f" (after step {step.get('depends_on', [])})" if step.get("depends_on") else ""
        print(f"    Step {step['step']}: {step['tool']}{deps}")
        print(f"           {step.get('description', '')}")

    print()
    print("Step 2: Execution...")
    print("  (In full mode, this calls live MCP servers)")
    print("  (Demo mode: showing plan only — use `make run` for full execution)")

    print()
    print("Step 3: Synthesis...")
    print("  (Would combine all tool results into a formatted response)")

    print()
    print(f"  Plan latency: {plan_result.get('latency_ms', '?')}ms")


async def main():
    print_section("AgentDesk Demo", "#")
    print()
    print("Running 3 example workflows to demonstrate the agent pipeline.")
    print("Using MOCK_MODE — no external API credentials needed.")
    print()

    for demo in DEMO_QUERIES:
        try:
            await run_demo_workflow(demo["name"], demo["query"], demo["description"])
        except Exception as e:
            print(f"\n  ERROR: {e}")
            print("  Make sure ANTHROPIC_API_KEY is set for planner LLM calls.")

    print_section("Demo Complete", "#")
    print()
    print("To run the full system with live MCP servers:")
    print("  1. docker compose up")
    print("  2. Open http://localhost:3000")
    print("  3. Try the queries above in the chat interface")
    print()


if __name__ == "__main__":
    asyncio.run(main())
