"""Tests for the Slack MCP server."""

import os
import pytest

os.environ["MOCK_MODE"] = "true"

from servers.slack_server import (
    search_messages,
    get_channel_history,
    list_channels,
    post_message,
    get_thread_replies,
    get_user_info,
    get_channels_summary,
    get_recent_mentions,
)


@pytest.mark.asyncio
async def test_search_messages():
    """Should find messages matching the query."""
    results = await search_messages(query="Feature X")
    assert isinstance(results, list)
    assert len(results) > 0
    for msg in results:
        assert "text" in msg
        assert "channel" in msg


@pytest.mark.asyncio
async def test_search_messages_channel_filter():
    """Should filter messages by channel."""
    results = await search_messages(query="Feature", channel="product")
    assert isinstance(results, list)
    for msg in results:
        assert msg["channel"] == "product"


@pytest.mark.asyncio
async def test_search_messages_no_results():
    """Should return empty for non-matching query."""
    results = await search_messages(query="zzz_nonexistent_zzz")
    assert results == []


@pytest.mark.asyncio
async def test_get_channel_history():
    """Should return recent messages from a channel."""
    messages = await get_channel_history(channel="engineering")
    assert isinstance(messages, list)
    assert len(messages) > 0


@pytest.mark.asyncio
async def test_list_channels():
    """Should return available channels."""
    channels = await list_channels()
    assert isinstance(channels, list)
    assert len(channels) > 0
    names = [c["name"] for c in channels]
    assert "engineering" in names
    assert "product" in names


@pytest.mark.asyncio
async def test_post_message():
    """Should simulate posting a message in mock mode."""
    result = await post_message(channel="engineering", text="Test message")
    assert result["status"] == "sent"
    assert "MOCK MODE" in result.get("note", "")


@pytest.mark.asyncio
async def test_get_thread_replies():
    """Should return replies to a thread."""
    replies = await get_thread_replies(channel="engineering", thread_ts="1740913200.000200")
    assert isinstance(replies, list)


@pytest.mark.asyncio
async def test_get_user_info():
    """Should return user profile."""
    user = await get_user_info("U002")
    assert user["name"] == "Sarah Chen"
    assert user["display_name"] == "sarah.chen"


@pytest.mark.asyncio
async def test_get_user_info_not_found():
    """Should return error for non-existent user."""
    result = await get_user_info("U999")
    assert "error" in result


@pytest.mark.asyncio
async def test_channels_summary_resource():
    """Should return formatted channel summary."""
    summary = await get_channels_summary()
    assert isinstance(summary, str)
    assert "#" in summary or "general" in summary


@pytest.mark.asyncio
async def test_recent_mentions_resource():
    """Should return formatted mentions summary."""
    mentions = await get_recent_mentions()
    assert isinstance(mentions, str)
