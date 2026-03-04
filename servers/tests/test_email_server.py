"""Tests for the Email MCP server."""

import os
import pytest

os.environ["MOCK_MODE"] = "true"

from servers.email_server import (
    search_emails,
    get_email,
    get_recent_emails,
    draft_email,
    get_thread,
    list_labels,
    get_unread_summary,
    get_recent_summary,
)


@pytest.mark.asyncio
async def test_search_emails():
    """Should find emails matching the query."""
    results = await search_emails(query="roadmap")
    assert isinstance(results, list)
    assert len(results) > 0
    for email in results:
        assert "id" in email
        assert "subject" in email
        assert "from" in email


@pytest.mark.asyncio
async def test_search_emails_from_filter():
    """Should find emails from a specific sender."""
    results = await search_emails(query="sarah")
    assert isinstance(results, list)
    assert len(results) > 0


@pytest.mark.asyncio
async def test_search_emails_no_results():
    """Should return empty for non-matching query."""
    results = await search_emails(query="zzz_nonexistent_zzz")
    assert results == []


@pytest.mark.asyncio
async def test_get_email():
    """Should return a specific email by ID."""
    email = await get_email("msg_001")
    assert email["id"] == "msg_001"
    assert "subject" in email
    assert "body" in email


@pytest.mark.asyncio
async def test_get_email_not_found():
    """Should return error for non-existent email."""
    result = await get_email("msg_nonexistent")
    assert "error" in result


@pytest.mark.asyncio
async def test_get_recent_emails():
    """Should return emails from the last N hours."""
    emails = await get_recent_emails(hours=168)  # 7 days
    assert isinstance(emails, list)


@pytest.mark.asyncio
async def test_draft_email():
    """Should create a draft without sending."""
    result = await draft_email(
        to="test@example.com",
        subject="Test Draft",
        body="This is a test draft email.",
    )
    assert result["status"] == "draft_created"
    assert "id" in result
    assert result["note"]  # Safety note should be present


@pytest.mark.asyncio
async def test_draft_email_reply():
    """Should create a reply draft."""
    result = await draft_email(
        to="sarah@company.com",
        subject="Re: Roadmap",
        body="Thanks for sharing!",
        reply_to_id="msg_001",
    )
    assert result["status"] == "draft_created"
    assert result["reply_to_id"] == "msg_001"


@pytest.mark.asyncio
async def test_get_thread():
    """Should return all emails in a thread."""
    thread = await get_thread("thread_001")
    assert isinstance(thread, list)
    assert len(thread) > 0


@pytest.mark.asyncio
async def test_list_labels():
    """Should return Gmail labels."""
    labels = await list_labels()
    assert isinstance(labels, list)
    assert len(labels) > 0
    label_names = [l["name"] for l in labels]
    assert "INBOX" in label_names


@pytest.mark.asyncio
async def test_unread_summary_resource():
    """Should return a formatted unread summary."""
    summary = await get_unread_summary()
    assert isinstance(summary, str)


@pytest.mark.asyncio
async def test_recent_summary_resource():
    """Should return a formatted recent email summary."""
    summary = await get_recent_summary()
    assert isinstance(summary, str)
