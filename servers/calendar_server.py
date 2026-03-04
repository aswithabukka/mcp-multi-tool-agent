"""
Google Calendar MCP Server
Provides calendar event management via MCP protocol.
Transport: Streamable HTTP (port 8001)
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from mcp.server.fastmcp import FastMCP

from servers.config import MOCK_MODE, load_mock_data

mcp = FastMCP(
    "Calendar Server",
    instructions="Access Google Calendar for event management, scheduling, and availability checks",
    host="0.0.0.0",
    port=8001,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_dt(s: str) -> datetime:
    """Parse ISO datetime string to datetime object."""
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _filter_events_by_range(events: list[dict], start: datetime, end: datetime) -> list[dict]:
    """Filter events that fall within the given time range."""
    results = []
    for evt in events:
        evt_start = _parse_dt(evt["start"])
        if start <= evt_start <= end:
            results.append(evt)
    return sorted(results, key=lambda e: e["start"])


def _get_mock_events() -> list[dict]:
    return load_mock_data("calendar_events.json")


# Google Calendar API client (lazy init)
_google_service = None


def _get_google_service():
    global _google_service
    if _google_service is not None:
        return _google_service

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        token=None,
        refresh_token=os.getenv("GOOGLE_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    )
    _google_service = build("calendar", "v3", credentials=creds)
    return _google_service


def _google_events_to_dict(items: list) -> list[dict]:
    """Convert Google Calendar API event items to our standard dict format."""
    results = []
    for item in items:
        start = item.get("start", {}).get("dateTime", item.get("start", {}).get("date", ""))
        end = item.get("end", {}).get("dateTime", item.get("end", {}).get("date", ""))
        attendees = [a.get("email", "") for a in item.get("attendees", [])]
        results.append({
            "id": item["id"],
            "title": item.get("summary", "Untitled"),
            "start": start,
            "end": end,
            "attendees": attendees,
            "description": item.get("description", ""),
            "location": item.get("location", ""),
            "status": item.get("status", "confirmed"),
            "organizer": item.get("organizer", {}).get("email", ""),
        })
    return results


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool()
async def get_upcoming_events(days: int = 7) -> list[dict]:
    """
    Get upcoming calendar events for the next N days.

    Args:
        days: Number of days to look ahead (default: 7)

    Returns:
        List of events with title, start_time, end_time, attendees, and description
    """
    now = _now_utc()
    end = now + timedelta(days=days)

    if MOCK_MODE:
        events = _get_mock_events()
        return _filter_events_by_range(events, now, end)

    service = _get_google_service()
    result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=now.isoformat(),
            timeMax=end.isoformat(),
            singleEvents=True,
            orderBy="startTime",
            maxResults=50,
        )
        .execute()
    )
    return _google_events_to_dict(result.get("items", []))


@mcp.tool()
async def search_events(query: str, date_from: Optional[str] = None, date_to: Optional[str] = None) -> list[dict]:
    """
    Search calendar events by keyword in title, description, or attendees.

    Args:
        query: Search keyword (matches title, description, attendees)
        date_from: Start date for search range (ISO format, default: today)
        date_to: End date for search range (ISO format, default: 30 days from now)

    Returns:
        Matching events sorted by start time
    """
    start = _parse_dt(date_from) if date_from else _now_utc()
    end = _parse_dt(date_to) if date_to else _now_utc() + timedelta(days=30)

    if MOCK_MODE:
        events = _get_mock_events()
        ranged = _filter_events_by_range(events, start, end)
        q = query.lower()
        return [
            e for e in ranged
            if q in e["title"].lower()
            or q in e.get("description", "").lower()
            or any(q in a.lower() for a in e.get("attendees", []))
        ]

    service = _get_google_service()
    result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=start.isoformat(),
            timeMax=end.isoformat(),
            q=query,
            singleEvents=True,
            orderBy="startTime",
            maxResults=20,
        )
        .execute()
    )
    return _google_events_to_dict(result.get("items", []))


@mcp.tool()
async def create_event(
    title: str,
    start: str,
    end: str,
    attendees: list[str] | None = None,
    description: str = "",
    location: str = "",
) -> dict:
    """
    Create a new calendar event.

    Args:
        title: Event title/summary
        start: Start datetime in ISO format
        end: End datetime in ISO format
        attendees: List of attendee email addresses
        description: Event description
        location: Event location (physical or virtual)

    Returns:
        Created event details including the event ID
    """
    event = {
        "id": f"evt_new_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "title": title,
        "start": start,
        "end": end,
        "attendees": attendees or [],
        "description": description,
        "location": location,
        "status": "confirmed",
    }

    if MOCK_MODE:
        return {"status": "created", "event": event}

    service = _get_google_service()
    body = {
        "summary": title,
        "description": description,
        "location": location,
        "start": {"dateTime": start, "timeZone": "UTC"},
        "end": {"dateTime": end, "timeZone": "UTC"},
        "attendees": [{"email": e} for e in (attendees or [])],
    }
    created = service.events().insert(calendarId="primary", body=body).execute()
    return {"status": "created", "event": _google_events_to_dict([created])[0]}


@mcp.tool()
async def get_free_slots(date: str, duration_minutes: int = 30) -> list[dict]:
    """
    Find available time slots on a given day.

    Args:
        date: The date to check (YYYY-MM-DD format)
        duration_minutes: Desired slot duration in minutes (default: 30)

    Returns:
        List of available time slots with start and end times
    """
    day_start = datetime.fromisoformat(f"{date}T09:00:00+00:00")
    day_end = datetime.fromisoformat(f"{date}T18:00:00+00:00")

    if MOCK_MODE:
        events = _get_mock_events()
    else:
        service = _get_google_service()
        result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=day_start.isoformat(),
                timeMax=day_end.isoformat(),
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = _google_events_to_dict(result.get("items", []))

    day_events = _filter_events_by_range(events, day_start, day_end)

    # Find gaps between events
    slots = []
    current = day_start
    for evt in day_events:
        evt_start = _parse_dt(evt["start"])
        evt_end = _parse_dt(evt["end"])
        if (evt_start - current).total_seconds() >= duration_minutes * 60:
            slots.append({
                "start": current.isoformat(),
                "end": evt_start.isoformat(),
                "duration_minutes": int((evt_start - current).total_seconds() / 60),
            })
        current = max(current, evt_end)

    if (day_end - current).total_seconds() >= duration_minutes * 60:
        slots.append({
            "start": current.isoformat(),
            "end": day_end.isoformat(),
            "duration_minutes": int((day_end - current).total_seconds() / 60),
        })

    return slots


@mcp.tool()
async def update_event(event_id: str, updates: dict) -> dict:
    """
    Update an existing calendar event.

    Args:
        event_id: The ID of the event to update
        updates: Dictionary of fields to update (title, description, start, end, location)

    Returns:
        Updated event details
    """
    if MOCK_MODE:
        events = _get_mock_events()
        for evt in events:
            if evt["id"] == event_id:
                evt.update(updates)
                return {"status": "updated", "event": evt}
        return {"status": "error", "message": f"Event {event_id} not found"}

    service = _get_google_service()
    body = {}
    if "title" in updates:
        body["summary"] = updates["title"]
    if "description" in updates:
        body["description"] = updates["description"]
    if "start" in updates:
        body["start"] = {"dateTime": updates["start"], "timeZone": "UTC"}
    if "end" in updates:
        body["end"] = {"dateTime": updates["end"], "timeZone": "UTC"}
    if "location" in updates:
        body["location"] = updates["location"]

    updated = (
        service.events()
        .patch(calendarId="primary", eventId=event_id, body=body)
        .execute()
    )
    return {"status": "updated", "event": _google_events_to_dict([updated])[0]}


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------

@mcp.resource("calendar://today")
async def get_today_schedule() -> str:
    """Get today's complete schedule as a formatted summary."""
    events = await get_upcoming_events(days=1)
    if not events:
        return "No events scheduled for today."

    lines = ["Today's Schedule:", ""]
    for evt in events:
        start = _parse_dt(evt["start"]).strftime("%I:%M %p")
        end = _parse_dt(evt["end"]).strftime("%I:%M %p")
        attendees = ", ".join(evt.get("attendees", []))
        lines.append(f"• {start} – {end}: {evt['title']}")
        if attendees:
            lines.append(f"  Attendees: {attendees}")
        if evt.get("location"):
            lines.append(f"  Location: {evt['location']}")
        lines.append("")

    return "\n".join(lines)


@mcp.resource("calendar://week")
async def get_week_schedule() -> str:
    """Get this week's full schedule as a formatted summary."""
    events = await get_upcoming_events(days=7)
    if not events:
        return "No events scheduled this week."

    lines = ["This Week's Schedule:", ""]
    current_date = ""
    for evt in events:
        evt_date = _parse_dt(evt["start"]).strftime("%A, %B %d")
        if evt_date != current_date:
            current_date = evt_date
            lines.append(f"--- {current_date} ---")
        start = _parse_dt(evt["start"]).strftime("%I:%M %p")
        end = _parse_dt(evt["end"]).strftime("%I:%M %p")
        lines.append(f"  • {start} – {end}: {evt['title']}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
