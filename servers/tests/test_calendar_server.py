"""Tests for the Calendar MCP server."""

import os
import pytest

# Force mock mode for tests
os.environ["MOCK_MODE"] = "true"

from servers.calendar_server import (
    get_upcoming_events,
    search_events,
    create_event,
    get_free_slots,
    update_event,
    get_today_schedule,
    get_week_schedule,
)


@pytest.mark.asyncio
async def test_get_upcoming_events():
    """Should return events within the specified day range."""
    events = await get_upcoming_events(days=7)
    assert isinstance(events, list)
    # Mock data has events for the coming week
    for evt in events:
        assert "id" in evt
        assert "title" in evt
        assert "start" in evt
        assert "end" in evt
        assert "attendees" in evt


@pytest.mark.asyncio
async def test_get_upcoming_events_single_day():
    """Should return only today's events when days=1."""
    events = await get_upcoming_events(days=1)
    assert isinstance(events, list)


@pytest.mark.asyncio
async def test_search_events_by_keyword():
    """Should find events matching the query."""
    events = await search_events(query="Sarah")
    assert isinstance(events, list)
    # Our mock data has events with Sarah
    for evt in events:
        found = (
            "sarah" in evt["title"].lower()
            or "sarah" in evt.get("description", "").lower()
            or any("sarah" in a.lower() for a in evt.get("attendees", []))
        )
        assert found, f"Event '{evt['title']}' should contain 'Sarah'"


@pytest.mark.asyncio
async def test_search_events_no_results():
    """Should return empty list for non-matching query."""
    events = await search_events(query="zzz_nonexistent_zzz")
    assert events == []


@pytest.mark.asyncio
async def test_create_event():
    """Should create a mock event and return confirmation."""
    result = await create_event(
        title="Test Meeting",
        start="2026-03-10T10:00:00Z",
        end="2026-03-10T11:00:00Z",
        attendees=["test@example.com"],
        description="A test event",
    )
    assert result["status"] == "created"
    assert result["event"]["title"] == "Test Meeting"


@pytest.mark.asyncio
async def test_get_free_slots():
    """Should return available time slots for a given day."""
    slots = await get_free_slots(date="2026-03-03", duration_minutes=30)
    assert isinstance(slots, list)
    for slot in slots:
        assert "start" in slot
        assert "end" in slot
        assert "duration_minutes" in slot
        assert slot["duration_minutes"] >= 30


@pytest.mark.asyncio
async def test_update_event():
    """Should update an existing event."""
    result = await update_event("evt_001", {"title": "Updated Meeting"})
    assert result["status"] == "updated"
    assert result["event"]["title"] == "Updated Meeting"


@pytest.mark.asyncio
async def test_update_event_not_found():
    """Should return error for non-existent event."""
    result = await update_event("evt_nonexistent", {"title": "X"})
    assert result["status"] == "error"


@pytest.mark.asyncio
async def test_today_schedule_resource():
    """Should return a formatted string of today's schedule."""
    schedule = await get_today_schedule()
    assert isinstance(schedule, str)


@pytest.mark.asyncio
async def test_week_schedule_resource():
    """Should return a formatted string of this week's schedule."""
    schedule = await get_week_schedule()
    assert isinstance(schedule, str)
