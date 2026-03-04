"""
Slack MCP Server
Provides Slack workspace access via MCP protocol.
Transport: Streamable HTTP (port 8003)
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from mcp.server.fastmcp import FastMCP

from servers.config import MOCK_MODE, load_mock_data

mcp = FastMCP(
    "Slack Server",
    instructions="Access Slack for message search, channel history, and posting messages",
    host="0.0.0.0",
    port=8003,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _get_mock_data() -> dict:
    return load_mock_data("slack_messages.json")


_slack_client = None


def _get_slack_client():
    global _slack_client
    if _slack_client is not None:
        return _slack_client

    from slack_sdk import WebClient

    _slack_client = WebClient(token=os.getenv("SLACK_BOT_TOKEN"))
    return _slack_client


def _resolve_user(data: dict, user_id: str) -> str:
    """Resolve user ID to display name from mock data."""
    users = data.get("users", {})
    user = users.get(user_id, {})
    return user.get("display_name", user_id)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool()
async def search_messages(query: str, channel: Optional[str] = None, days: int = 7) -> list[dict]:
    """
    Search Slack messages by keyword.

    Args:
        query: Search keyword or phrase
        channel: Optional channel name to limit search (e.g., "engineering")
        days: Number of days to search back (default: 7)

    Returns:
        List of matching messages with channel, user, text, and timestamp
    """
    if MOCK_MODE:
        data = _get_mock_data()
        cutoff = _now_utc() - timedelta(days=days)
        q = query.lower()
        results = []
        for msg in data["messages"]:
            msg_date = datetime.fromisoformat(msg["date"].replace("Z", "+00:00"))
            if msg_date < cutoff:
                continue
            if channel and msg.get("channel_name") != channel:
                continue
            if q in msg["text"].lower():
                results.append({
                    "channel": msg["channel_name"],
                    "user": _resolve_user(data, msg["user"]),
                    "text": msg["text"],
                    "date": msg["date"],
                    "thread_ts": msg.get("thread_ts"),
                    "reactions": msg.get("reactions", []),
                })
        return results

    client = _get_slack_client()
    search_query = query
    if channel:
        search_query = f"in:#{channel} {query}"
    result = client.search_messages(query=search_query, count=20)
    messages = result.get("messages", {}).get("matches", [])
    return [
        {
            "channel": m.get("channel", {}).get("name", ""),
            "user": m.get("username", ""),
            "text": m.get("text", ""),
            "date": datetime.fromtimestamp(float(m.get("ts", 0)), tz=timezone.utc).isoformat(),
            "thread_ts": m.get("ts"),
        }
        for m in messages
    ]


@mcp.tool()
async def get_channel_history(channel: str, limit: int = 20) -> list[dict]:
    """
    Get recent messages from a Slack channel.

    Args:
        channel: Channel name (e.g., "engineering", "product")
        limit: Number of recent messages to return (default: 20)

    Returns:
        List of messages with user, text, timestamp, and reactions
    """
    if MOCK_MODE:
        data = _get_mock_data()
        channel_msgs = [
            {
                "user": _resolve_user(data, msg["user"]),
                "text": msg["text"],
                "date": msg["date"],
                "thread_ts": msg.get("thread_ts"),
                "reactions": msg.get("reactions", []),
                "is_thread_reply": msg.get("thread_ts") is not None,
            }
            for msg in data["messages"]
            if msg.get("channel_name") == channel
        ]
        return sorted(channel_msgs, key=lambda m: m["date"], reverse=True)[:limit]

    client = _get_slack_client()
    # Look up channel ID by name
    channels_resp = client.conversations_list(types="public_channel")
    channel_id = None
    for ch in channels_resp.get("channels", []):
        if ch["name"] == channel:
            channel_id = ch["id"]
            break
    if not channel_id:
        return [{"error": f"Channel #{channel} not found"}]

    result = client.conversations_history(channel=channel_id, limit=limit)
    return [
        {
            "user": m.get("user", ""),
            "text": m.get("text", ""),
            "date": datetime.fromtimestamp(float(m.get("ts", 0)), tz=timezone.utc).isoformat(),
            "thread_ts": m.get("thread_ts"),
        }
        for m in result.get("messages", [])
    ]


@mcp.tool()
async def list_channels() -> list[dict]:
    """
    List all accessible Slack channels.

    Returns:
        List of channels with id, name, topic, and member count
    """
    if MOCK_MODE:
        data = _get_mock_data()
        return data["channels"]

    client = _get_slack_client()
    result = client.conversations_list(types="public_channel", limit=100)
    return [
        {
            "id": ch["id"],
            "name": ch["name"],
            "topic": ch.get("topic", {}).get("value", ""),
            "num_members": ch.get("num_members", 0),
            "is_member": ch.get("is_member", False),
        }
        for ch in result.get("channels", [])
    ]


@mcp.tool()
async def post_message(channel: str, text: str) -> dict:
    """
    Post a message to a Slack channel.

    Args:
        channel: Channel name to post to
        text: Message text to post

    Returns:
        Confirmation with message details
    """
    if MOCK_MODE:
        return {
            "status": "sent",
            "channel": channel,
            "text": text,
            "ts": str(_now_utc().timestamp()),
            "note": "[MOCK MODE] Message simulated — not actually posted.",
        }

    client = _get_slack_client()
    # Look up channel ID
    channels_resp = client.conversations_list(types="public_channel")
    channel_id = None
    for ch in channels_resp.get("channels", []):
        if ch["name"] == channel:
            channel_id = ch["id"]
            break
    if not channel_id:
        return {"error": f"Channel #{channel} not found"}

    result = client.chat_postMessage(channel=channel_id, text=text)
    return {
        "status": "sent",
        "channel": channel,
        "ts": result.get("ts", ""),
    }


@mcp.tool()
async def get_thread_replies(channel: str, thread_ts: str) -> list[dict]:
    """
    Get replies in a Slack thread.

    Args:
        channel: Channel name where the thread exists
        thread_ts: Timestamp of the parent message

    Returns:
        List of thread replies
    """
    if MOCK_MODE:
        data = _get_mock_data()
        replies = [
            {
                "user": _resolve_user(data, msg["user"]),
                "text": msg["text"],
                "date": msg["date"],
                "reactions": msg.get("reactions", []),
            }
            for msg in data["messages"]
            if msg.get("thread_ts") == thread_ts
        ]
        return replies

    client = _get_slack_client()
    channels_resp = client.conversations_list(types="public_channel")
    channel_id = None
    for ch in channels_resp.get("channels", []):
        if ch["name"] == channel:
            channel_id = ch["id"]
            break
    if not channel_id:
        return [{"error": f"Channel #{channel} not found"}]

    result = client.conversations_replies(channel=channel_id, ts=thread_ts)
    return [
        {
            "user": m.get("user", ""),
            "text": m.get("text", ""),
            "date": datetime.fromtimestamp(float(m.get("ts", 0)), tz=timezone.utc).isoformat(),
        }
        for m in result.get("messages", [])
    ]


@mcp.tool()
async def get_user_info(user_id: str) -> dict:
    """
    Get Slack user profile information.

    Args:
        user_id: The Slack user ID (e.g., "U001")

    Returns:
        User profile with name, display name, and email
    """
    if MOCK_MODE:
        data = _get_mock_data()
        user = data.get("users", {}).get(user_id)
        if user:
            return user
        return {"error": f"User {user_id} not found"}

    client = _get_slack_client()
    result = client.users_info(user=user_id)
    profile = result.get("user", {}).get("profile", {})
    return {
        "name": profile.get("real_name", ""),
        "display_name": profile.get("display_name", ""),
        "email": profile.get("email", ""),
    }


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------

@mcp.resource("slack://channels")
async def get_channels_summary() -> str:
    """List of channels with recent activity summary."""
    channels = await list_channels()
    lines = ["Slack Channels:", ""]
    for ch in channels:
        lines.append(f"• #{ch['name']} ({ch.get('num_members', '?')} members)")
        if ch.get("topic"):
            lines.append(f"  Topic: {ch['topic']}")
    return "\n".join(lines)


@mcp.resource("slack://mentions")
async def get_recent_mentions() -> str:
    """Recent mentions of the user."""
    if MOCK_MODE:
        data = _get_mock_data()
        mentions = [
            msg for msg in data["messages"]
            if "@aswitha" in msg["text"].lower() or "U001" in msg.get("user", "")
        ]
        if not mentions:
            return "No recent mentions."
        lines = ["Recent Mentions:", ""]
        for msg in mentions:
            lines.append(f"• #{msg['channel_name']} — {_resolve_user(data, msg['user'])}: {msg['text'][:100]}")
        return "\n".join(lines)

    results = await search_messages("@me", days=7)
    if not results:
        return "No recent mentions."
    lines = ["Recent Mentions:", ""]
    for msg in results:
        lines.append(f"• #{msg['channel']} — {msg['user']}: {msg['text'][:100]}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
