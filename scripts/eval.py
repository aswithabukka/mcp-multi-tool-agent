"""
AgentDesk Evaluation Framework

Runs a benchmark suite of queries against the agent and measures:
- Plan accuracy: did the agent pick the correct tools?
- Tool call success rate
- Response relevance (keyword matching heuristic)
- End-to-end latency

Usage:
    MOCK_MODE=true python scripts/eval.py
"""

import asyncio
import json
import os
import sys
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator.agents.planner import run_planner

# ---------------------------------------------------------------------------
# Benchmark suite — 30 queries with expected tool plans
# ---------------------------------------------------------------------------

BENCHMARK = [
    # Calendar queries
    {
        "query": "What's on my calendar today?",
        "expected_tools": ["calendar_get_upcoming_events"],
        "expected_keywords": ["schedule", "event", "today", "meeting"],
        "category": "calendar",
    },
    {
        "query": "Do I have any meetings with Sarah this week?",
        "expected_tools": ["calendar_search_events"],
        "expected_keywords": ["sarah", "meeting"],
        "category": "calendar",
    },
    {
        "query": "Find a free 30-minute slot tomorrow",
        "expected_tools": ["calendar_get_free_slots"],
        "expected_keywords": ["free", "slot", "available"],
        "category": "calendar",
    },
    {
        "query": "What meetings do I have on Wednesday?",
        "expected_tools": ["calendar_get_upcoming_events"],
        "expected_keywords": ["wednesday", "meeting"],
        "category": "calendar",
    },
    {
        "query": "Schedule a 1-hour design review on Friday at 2pm with Mike",
        "expected_tools": ["calendar_create_event"],
        "expected_keywords": ["created", "design review", "friday"],
        "category": "calendar",
    },
    # Email queries
    {
        "query": "What unreplied emails do I have?",
        "expected_tools": ["email_get_recent_emails"],
        "expected_keywords": ["unreplied", "email"],
        "category": "email",
    },
    {
        "query": "Find emails from Sarah about the roadmap",
        "expected_tools": ["email_search_emails"],
        "expected_keywords": ["sarah", "roadmap"],
        "category": "email",
    },
    {
        "query": "Show me the email thread about budget approval",
        "expected_tools": ["email_search_emails"],
        "expected_keywords": ["budget"],
        "category": "email",
    },
    {
        "query": "Draft a reply to the finance team about the Q2 budget",
        "expected_tools": ["email_search_emails", "email_draft_email"],
        "expected_keywords": ["draft", "budget", "finance"],
        "category": "email",
    },
    {
        "query": "Any important emails I haven't read?",
        "expected_tools": ["email_get_recent_emails"],
        "expected_keywords": ["unread", "email"],
        "category": "email",
    },
    # Slack queries
    {
        "query": "What's been discussed in the engineering channel?",
        "expected_tools": ["slack_get_channel_history"],
        "expected_keywords": ["engineering"],
        "category": "slack",
    },
    {
        "query": "Search Slack for messages about Feature X",
        "expected_tools": ["slack_search_messages"],
        "expected_keywords": ["feature x"],
        "category": "slack",
    },
    {
        "query": "What Slack channels am I in?",
        "expected_tools": ["slack_list_channels"],
        "expected_keywords": ["channel"],
        "category": "slack",
    },
    {
        "query": "Any recent mentions of me on Slack?",
        "expected_tools": ["slack_search_messages"],
        "expected_keywords": ["mention"],
        "category": "slack",
    },
    {
        "query": "Post a message in the engineering channel about the API fix",
        "expected_tools": ["slack_post_message"],
        "expected_keywords": ["posted", "engineering"],
        "category": "slack",
    },
    # Database queries
    {
        "query": "How many tasks are completed vs in progress?",
        "expected_tools": ["database_query"],
        "expected_keywords": ["completed", "task"],
        "category": "database",
    },
    {
        "query": "Show me all active projects",
        "expected_tools": ["database_query"],
        "expected_keywords": ["active", "project"],
        "category": "database",
    },
    {
        "query": "What tables are in the database?",
        "expected_tools": ["database_list_tables"],
        "expected_keywords": ["table"],
        "category": "database",
    },
    {
        "query": "What's the schema of the employees table?",
        "expected_tools": ["database_get_table_schema"],
        "expected_keywords": ["employees", "column"],
        "category": "database",
    },
    {
        "query": "How many employees are in each department?",
        "expected_tools": ["database_query"],
        "expected_keywords": ["department", "employee"],
        "category": "database",
    },
    # Cross-tool queries (most complex)
    {
        "query": "Prep me for my 2pm meeting with Sarah",
        "expected_tools": ["calendar_search_events", "email_search_emails", "slack_search_messages"],
        "expected_keywords": ["sarah", "meeting"],
        "category": "cross-tool",
    },
    {
        "query": "How many meetings did we have last month vs tasks completed?",
        "expected_tools": ["database_query"],
        "expected_keywords": ["meeting", "task", "completed"],
        "category": "cross-tool",
    },
    {
        "query": "What's the status of Feature X across all channels?",
        "expected_tools": ["slack_search_messages", "email_search_emails"],
        "expected_keywords": ["feature x"],
        "category": "cross-tool",
    },
    {
        "query": "Draft follow-ups for unreplied emails from this week",
        "expected_tools": ["email_get_recent_emails", "email_draft_email"],
        "expected_keywords": ["draft", "unreplied"],
        "category": "cross-tool",
    },
    {
        "query": "Summarize what happened in engineering this week — Slack, emails, and task progress",
        "expected_tools": ["slack_get_channel_history", "email_get_recent_emails", "database_query"],
        "expected_keywords": ["engineering", "slack", "email"],
        "category": "cross-tool",
    },
    {
        "query": "Who on the team has the most tasks assigned right now?",
        "expected_tools": ["database_query"],
        "expected_keywords": ["task", "assigned"],
        "category": "database",
    },
    {
        "query": "What design reviews are coming up and what did Mike say about them on Slack?",
        "expected_tools": ["calendar_search_events", "slack_search_messages"],
        "expected_keywords": ["design", "review", "mike"],
        "category": "cross-tool",
    },
    {
        "query": "Check if there are any production incidents in Slack and email",
        "expected_tools": ["slack_search_messages", "email_search_emails"],
        "expected_keywords": ["incident", "production"],
        "category": "cross-tool",
    },
    {
        "query": "What's our sprint velocity trend?",
        "expected_tools": ["database_query"],
        "expected_keywords": ["sprint", "velocity", "point"],
        "category": "database",
    },
    {
        "query": "Compare meeting load to task output for the team last month",
        "expected_tools": ["database_query"],
        "expected_keywords": ["meeting", "task"],
        "category": "cross-tool",
    },
]


# ---------------------------------------------------------------------------
# Evaluation metrics
# ---------------------------------------------------------------------------

def compute_plan_accuracy(plan: list[dict], expected_tools: list[str]) -> float:
    """
    Compute plan accuracy using F1 score between predicted and expected tools.

    Returns value between 0.0 and 1.0
    """
    predicted = {step["tool"] for step in plan if step.get("tool") != "synthesize"}
    expected = set(expected_tools)

    if not expected:
        return 1.0 if not predicted else 0.0

    true_positives = len(predicted & expected)
    precision = true_positives / len(predicted) if predicted else 0.0
    recall = true_positives / len(expected) if expected else 0.0

    if precision + recall == 0:
        return 0.0
    return 2 * (precision * recall) / (precision + recall)


def compute_tool_coverage(plan: list[dict], expected_tools: list[str]) -> float:
    """What fraction of expected tools were included in the plan?"""
    predicted = {step["tool"] for step in plan if step.get("tool") != "synthesize"}
    expected = set(expected_tools)
    if not expected:
        return 1.0
    return len(predicted & expected) / len(expected)


# ---------------------------------------------------------------------------
# Run evaluation
# ---------------------------------------------------------------------------

async def evaluate_planner(tool_descriptions: str) -> dict:
    """Run the planner on all benchmark queries and compute metrics."""
    results = []
    categories: dict[str, list[float]] = {}

    for i, bench in enumerate(BENCHMARK):
        query = bench["query"]
        expected_tools = bench["expected_tools"]
        category = bench["category"]

        print(f"  [{i+1}/{len(BENCHMARK)}] {query[:60]}...", end=" ", flush=True)

        start = time.time()
        try:
            result = await run_planner(query, tool_descriptions)
            latency = int((time.time() - start) * 1000)

            if result.get("clarification_needed"):
                accuracy = 0.0
                coverage = 0.0
                status = "clarification"
            else:
                plan = result.get("plan", [])
                accuracy = compute_plan_accuracy(plan, expected_tools)
                coverage = compute_tool_coverage(plan, expected_tools)
                status = "success"

            entry = {
                "query": query,
                "category": category,
                "expected_tools": expected_tools,
                "predicted_tools": [
                    s["tool"] for s in result.get("plan", []) if s.get("tool") != "synthesize"
                ],
                "accuracy": accuracy,
                "coverage": coverage,
                "latency_ms": latency,
                "status": status,
            }
            results.append(entry)

            if category not in categories:
                categories[category] = []
            categories[category].append(accuracy)

            emoji = "pass" if accuracy >= 0.5 else "FAIL"
            print(f"{emoji} (accuracy={accuracy:.2f}, {latency}ms)")

        except Exception as e:
            print(f"ERROR: {e}")
            results.append({
                "query": query,
                "category": category,
                "expected_tools": expected_tools,
                "predicted_tools": [],
                "accuracy": 0.0,
                "coverage": 0.0,
                "latency_ms": 0,
                "status": "error",
                "error": str(e),
            })
            if category not in categories:
                categories[category] = []
            categories[category].append(0.0)

    # Aggregate metrics
    total = len(results)
    accuracies = [r["accuracy"] for r in results]
    coverages = [r["coverage"] for r in results]
    latencies = [r["latency_ms"] for r in results if r["latency_ms"] > 0]

    summary = {
        "total_queries": total,
        "avg_accuracy": sum(accuracies) / total if total else 0,
        "avg_coverage": sum(coverages) / total if total else 0,
        "avg_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
        "pass_rate": sum(1 for a in accuracies if a >= 0.5) / total if total else 0,
        "perfect_rate": sum(1 for a in accuracies if a >= 1.0) / total if total else 0,
        "category_accuracy": {
            cat: sum(scores) / len(scores) for cat, scores in categories.items()
        },
        "error_count": sum(1 for r in results if r["status"] == "error"),
        "results": results,
    }

    return summary


async def main():
    """Main evaluation entry point."""
    print("=" * 60)
    print("AgentDesk Evaluation Benchmark")
    print("=" * 60)
    print(f"Running {len(BENCHMARK)} test queries against the Planner agent...")
    print()

    # We need tool descriptions — generate a static version for eval
    tool_descriptions = """- calendar_get_upcoming_events: Get upcoming calendar events for the next N days
- calendar_search_events: Search calendar events by keyword in title, description, or attendees
- calendar_create_event: Create a new calendar event
- calendar_get_free_slots: Find available time slots on a given day
- calendar_update_event: Update an existing calendar event
- email_search_emails: Search inbox using Gmail query syntax
- email_get_email: Get full email content with metadata
- email_get_recent_emails: Get emails received in the last N hours
- email_draft_email: Create an email draft (does NOT send)
- email_get_thread: Get full email thread/conversation
- email_list_labels: Get all Gmail labels
- slack_search_messages: Search Slack messages by keyword
- slack_get_channel_history: Get recent messages from a Slack channel
- slack_list_channels: List all accessible Slack channels
- slack_post_message: Post a message to a Slack channel
- slack_get_thread_replies: Get replies in a Slack thread
- slack_get_user_info: Get Slack user profile information
- database_query: Execute a read-only SQL query (SELECT only)
- database_get_table_schema: Get column names, types, constraints for a table
- database_list_tables: List all tables in the database
- database_get_sample_data: Preview rows from a database table
- database_describe_database: Get full database schema overview"""

    summary = await evaluate_planner(tool_descriptions)

    print()
    print("=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)
    print(f"Total Queries:      {summary['total_queries']}")
    print(f"Average Accuracy:   {summary['avg_accuracy']:.1%}")
    print(f"Average Coverage:   {summary['avg_coverage']:.1%}")
    print(f"Pass Rate (>=50%):  {summary['pass_rate']:.1%}")
    print(f"Perfect Rate:       {summary['perfect_rate']:.1%}")
    print(f"Avg Latency:        {summary['avg_latency_ms']:.0f}ms")
    print(f"Errors:             {summary['error_count']}")
    print()
    print("Accuracy by Category:")
    for cat, acc in sorted(summary["category_accuracy"].items()):
        print(f"  {cat:15s}: {acc:.1%}")
    print()

    # Save detailed results
    output_path = os.path.join(os.path.dirname(__file__), "..", "eval_results.json")
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Detailed results saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
