# Task & Calendar Productivity Application (Gemini 4 Sprints)

An integrated task-management and **Google Calendar** productivity application for real-time scheduling, sprint planning, and workflow automation.

## Core Features
* **Sprint Task Management:** Create, filter, update, and delete sprint tasks with validated priorities (`low`, `medium`, `high`) and durations.
* **Google Calendar Sync (Dry-Run & Live):** Generates Google Calendar API v3 event payloads in safe `dry_run` mode out of the box, with OAuth2 support for live calendar insertion.
* **Workflow Automation:** Reduces manual scheduling overhead through automated task-to-calendar synchronization.

## API Endpoints
* `GET /health` - Service health check
* `GET /tasks` - List tasks (optional `?status=` and `?priority=` filters)
* `POST /tasks` - Create a sprint task (supports `sync_calendar: true` for instant dry-run event preview)
* `GET /tasks/<id>` - Retrieve a task by ID
* `PATCH /tasks/<id>` - Update task status, priority, title, or duration
* `DELETE /tasks/<id>` - Delete a task
* `POST /tasks/<id>/sync` - Sync an existing task to Google Calendar (`dry_run: true` by default)

## Tech Stack
* Python, Flask, Google Calendar API, python-dotenv, pytest

## Setup & Verification (2-Minute Local Run)
```bash
git clone https://github.com/10xonkar/gemini-4-sprint.git
cd gemini-4-sprint
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the test suite:
```bash
pytest -v
```

Start the API server locally:
```bash
python app.py
```

Verify with `curl` in a second terminal:
```bash
curl -s http://127.0.0.1:5000/health
curl -s -X POST http://127.0.0.1:5000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Sprint review", "duration_minutes": 45, "priority": "high", "sync_calendar": true}'
```

*(Optional) For live Google Calendar insertion (`dry_run: false`), place your OAuth2 `credentials.json` in the project root (ignored by `.gitignore`).*
