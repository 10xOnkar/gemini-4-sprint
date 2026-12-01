"""Google Calendar integration helper for scheduling sprint tasks."""

import os
from datetime import datetime, timedelta
from typing import Any, Dict


def schedule_task_event(
    title: str,
    start_time: datetime,
    duration_minutes: int = 45,
    timezone: str = "Asia/Kolkata",
    dry_run: bool = True,
    credentials_path: str = "credentials.json",
) -> Dict[str, Any]:
    """Build a Google Calendar event payload and optionally insert it via API.

    Args:
        title: Task title used as the calendar event summary.
        start_time: Scheduled start timestamp.
        duration_minutes: Event duration in minutes (must be > 0).
        timezone: IANA timezone name for the event.
        dry_run: If True, returns the event payload without making an API call.
        credentials_path: Path to OAuth2 client credentials JSON for live mode.

    Returns:
        Dictionary describing sync status, mode, and the Google Calendar event body.
    """
    cleaned_title = title.strip() if isinstance(title, str) else ""
    if not cleaned_title:
        raise ValueError("Task title must be a non-empty string.")
    if duration_minutes < 1:
        raise ValueError("duration_minutes must be at least 1.")

    end_time = start_time + timedelta(minutes=duration_minutes)

    event_body: Dict[str, Any] = {
        "summary": f"[Sprint] {cleaned_title}",
        "description": "Scheduled automatically via Gemini 4 Sprints productivity app.",
        "start": {
            "dateTime": start_time.isoformat(),
            "timeZone": timezone,
        },
        "end": {
            "dateTime": end_time.isoformat(),
            "timeZone": timezone,
        },
    }

    if dry_run:
        return {
            "synced": False,
            "mode": "dry_run",
            "event": event_body,
        }

    if not os.path.exists(credentials_path):
        raise FileNotFoundError(
            f"Google OAuth credentials not found at '{credentials_path}'. "
            "Use dry_run=True or provide credentials.json for live Google Calendar sync."
        )

    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    scopes = ["https://www.googleapis.com/auth/calendar.events"]
    token_path = "token.json"
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, scopes)
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(credentials_path, scopes)
        creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())

    service = build("calendar", "v3", credentials=creds)
    created = service.events().insert(calendarId="primary", body=event_body).execute()
    return {
        "synced": True,
        "mode": "live",
        "event_id": created.get("id"),
        "event": created,
    }
