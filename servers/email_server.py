"""
Gmail MCP Server
Provides email search, reading, and draft creation via MCP protocol.
SAFETY: Never auto-sends emails — only creates drafts.
Transport: Streamable HTTP (port 8002)
"""

import base64
import os
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
from typing import Optional

from mcp.server.fastmcp import FastMCP

from servers.config import MOCK_MODE, load_mock_data

mcp = FastMCP(
    "Email Server",
    instructions="Access Gmail for email search, reading, and draft creation. Drafts only — never sends.",
    host="0.0.0.0",
    port=8002,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _get_mock_emails() -> list[dict]:
    return load_mock_data("emails.json")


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
    _google_service = build("gmail", "v1", credentials=creds)
    return _google_service


def _parse_gmail_message(msg: dict) -> dict:
    """Parse a Gmail API message into our standard format."""
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    body = ""
    payload = msg.get("payload", {})
    if "body" in payload and payload["body"].get("data"):
        body = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")
    elif "parts" in payload:
        for part in payload["parts"]:
            if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
                body = base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
                break

    return {
        "id": msg["id"],
        "thread_id": msg.get("threadId", ""),
        "subject": headers.get("subject", "No Subject"),
        "from": headers.get("from", ""),
        "to": [t.strip() for t in headers.get("to", "").split(",") if t.strip()],
        "date": headers.get("date", ""),
        "body": body,
        "labels": msg.get("labelIds", []),
        "is_read": "UNREAD" not in msg.get("labelIds", []),
        "has_attachments": any(
            p.get("filename") for p in payload.get("parts", []) if p.get("filename")
        ),
    }


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool()
async def search_emails(query: str, max_results: int = 10) -> list[dict]:
    """
    Search inbox using Gmail query syntax (e.g., "from:sarah subject:roadmap").

    Args:
        query: Gmail search query string
        max_results: Maximum number of results to return (default: 10)

    Returns:
        List of matching emails with subject, from, date, and body preview
    """
    if MOCK_MODE:
        emails = _get_mock_emails()
        q = query.lower()
        results = []
        for email in emails:
            searchable = f"{email['subject']} {email['from']} {email['body']} {' '.join(email.get('to', []))}".lower()
            if q in searchable or any(
                term.split(":")[-1] in searchable
                for term in q.split()
                if ":" in term
            ):
                results.append(email)
        return results[:max_results]

    service = _get_google_service()
    result = service.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    messages = result.get("messages", [])
    parsed = []
    for msg_ref in messages:
        msg = service.users().messages().get(userId="me", id=msg_ref["id"], format="full").execute()
        parsed.append(_parse_gmail_message(msg))
    return parsed


@mcp.tool()
async def get_email(email_id: str) -> dict:
    """
    Get full email content with metadata.

    Args:
        email_id: The email message ID

    Returns:
        Complete email with subject, from, to, date, body, and labels
    """
    if MOCK_MODE:
        emails = _get_mock_emails()
        for email in emails:
            if email["id"] == email_id:
                return email
        return {"error": f"Email {email_id} not found"}

    service = _get_google_service()
    msg = service.users().messages().get(userId="me", id=email_id, format="full").execute()
    return _parse_gmail_message(msg)


@mcp.tool()
async def get_recent_emails(hours: int = 24) -> list[dict]:
    """
    Get emails received in the last N hours.

    Args:
        hours: Number of hours to look back (default: 24)

    Returns:
        List of recent emails sorted by date (newest first)
    """
    cutoff = _now_utc() - timedelta(hours=hours)

    if MOCK_MODE:
        emails = _get_mock_emails()
        recent = [e for e in emails if _parse_dt(e["date"]) >= cutoff]
        return sorted(recent, key=lambda e: e["date"], reverse=True)

    query = f"after:{int(cutoff.timestamp())}"
    return await search_emails(query, max_results=20)


@mcp.tool()
async def draft_email(
    to: str,
    subject: str,
    body: str,
    reply_to_id: Optional[str] = None,
) -> dict:
    """
    Create an email draft. DOES NOT SEND — saves as draft for review.

    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body text
        reply_to_id: Optional message ID to reply to (creates a reply draft)

    Returns:
        Confirmation with draft details
    """
    draft = {
        "to": to,
        "subject": subject,
        "body": body,
        "reply_to_id": reply_to_id,
        "status": "draft_created",
        "note": "Draft saved. Review and send manually from Gmail.",
    }

    if MOCK_MODE:
        draft["id"] = f"draft_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        return draft

    service = _get_google_service()
    message = MIMEText(body)
    message["to"] = to
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    draft_body: dict = {"message": {"raw": raw}}
    if reply_to_id:
        draft_body["message"]["threadId"] = reply_to_id

    created = service.users().drafts().create(userId="me", body=draft_body).execute()
    draft["id"] = created["id"]
    return draft


@mcp.tool()
async def get_thread(thread_id: str) -> list[dict]:
    """
    Get full email thread/conversation.

    Args:
        thread_id: The thread ID

    Returns:
        List of emails in the thread, ordered chronologically
    """
    if MOCK_MODE:
        emails = _get_mock_emails()
        thread = [e for e in emails if e.get("thread_id") == thread_id]
        return sorted(thread, key=lambda e: e["date"])

    service = _get_google_service()
    result = service.users().threads().get(userId="me", id=thread_id, format="full").execute()
    return [_parse_gmail_message(msg) for msg in result.get("messages", [])]


@mcp.tool()
async def list_labels() -> list[dict]:
    """
    Get all Gmail labels.

    Returns:
        List of labels with id and name
    """
    if MOCK_MODE:
        return [
            {"id": "INBOX", "name": "INBOX"},
            {"id": "SENT", "name": "SENT"},
            {"id": "STARRED", "name": "STARRED"},
            {"id": "IMPORTANT", "name": "IMPORTANT"},
            {"id": "CATEGORY_UPDATES", "name": "CATEGORY_UPDATES"},
            {"id": "DRAFT", "name": "DRAFT"},
        ]

    service = _get_google_service()
    result = service.users().labels().list(userId="me").execute()
    return [{"id": l["id"], "name": l["name"]} for l in result.get("labels", [])]


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------

@mcp.resource("email://inbox/unread")
async def get_unread_summary() -> str:
    """Count and summary of unread emails."""
    if MOCK_MODE:
        emails = _get_mock_emails()
        unread = [e for e in emails if not e.get("is_read", True)]
    else:
        results = await search_emails("is:unread", max_results=20)
        unread = results

    if not unread:
        return "No unread emails."

    lines = [f"Unread Emails: {len(unread)}", ""]
    for email in unread:
        lines.append(f"• From: {email['from']}")
        lines.append(f"  Subject: {email['subject']}")
        lines.append("")
    return "\n".join(lines)


@mcp.resource("email://inbox/recent")
async def get_recent_summary() -> str:
    """Last 10 emails summarized."""
    emails = await get_recent_emails(hours=72)
    emails = emails[:10]

    if not emails:
        return "No recent emails."

    lines = ["Recent Emails (last 72 hours):", ""]
    for email in emails:
        date = _parse_dt(email["date"]).strftime("%b %d, %I:%M %p")
        lines.append(f"• [{date}] From: {email['from']}")
        lines.append(f"  Subject: {email['subject']}")
        preview = email.get("body", "")[:100].replace("\n", " ")
        if preview:
            lines.append(f"  Preview: {preview}...")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
