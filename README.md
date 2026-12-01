# Gemini 4 Sprints

An integrated task-management and **Google Calendar** productivity application for real-time scheduling, sprint planning, and workflow automation.

## Core Features
* **Sprint Task Management:** Organizes tasks into structured sprints with priorities and deadlines.
* **Google Calendar Sync:** Schedules and updates sprint tasks directly as calendar blocks in real time.
* **Workflow Automation:** Reduces manual scheduling overhead through automated task-to-calendar synchronization.

## Tech Stack
* Python, Flask, PostgreSQL, Google Calendar API

## Setup & Usage
```bash
git clone https://github.com/10xonkar/gemini-4-sprints.git
cd gemini-4-sprints
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

1. Place your Google OAuth `credentials.json` in the project root.
2. Configure `.env`:
```env
FLASK_APP=app.py
DATABASE_URL=postgresql://user:password@localhost:5432/gemini4sprints
```

Run locally:
```bash
flask run
```