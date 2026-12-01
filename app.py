"""Flask backend for Gemini 4 Sprints task management and Google Calendar sync."""

import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from flask import Flask, jsonify, request
from calendar_sync import schedule_task_event

VALID_PRIORITIES = {"low", "medium", "high"}
VALID_STATUSES = {"pending", "in_progress", "completed"}


class TaskStore:
    """Thread-safe-style in-memory sprint task repository with monotonic IDs."""

    def __init__(self) -> None:
        self._tasks: List[Dict[str, Any]] = []
        self._next_id: int = 1

    def reset(self) -> None:
        """Clear all stored tasks and reset the ID counter."""
        self._tasks.clear()
        self._next_id = 1

    def list(
        self, status: Optional[str] = None, priority: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Return tasks optionally filtered by status and priority."""
        results = self._tasks
        if status is not None:
            results = [t for t in results if t["status"] == status]
        if priority is not None:
            results = [t for t in results if t["priority"] == priority]
        return list(results)

    def get(self, task_id: int) -> Optional[Dict[str, Any]]:
        """Return a single task by ID or None if not found."""
        return next((t for t in self._tasks if t["id"] == task_id), None)

    def create(
        self,
        title: str,
        duration_minutes: int,
        priority: str,
        calendar_event: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create and store a new sprint task."""
        task: Dict[str, Any] = {
            "id": self._next_id,
            "title": title,
            "duration_minutes": duration_minutes,
            "priority": priority,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if calendar_event is not None:
            task["calendar_event"] = calendar_event
        self._tasks.append(task)
        self._next_id += 1
        return task

    def delete(self, task_id: int) -> bool:
        """Delete a task by ID. Returns True if deleted, False if missing."""
        task = self.get(task_id)
        if task is None:
            return False
        self._tasks.remove(task)
        return True


app = Flask(__name__)
store = TaskStore()


def _parse_duration(value: Any, default: int = 45) -> int:
    """Validate and convert duration_minutes to a positive integer."""
    if value is None:
        return default
    if isinstance(value, bool):
        raise ValueError("duration_minutes must be an integer.")
    try:
        minutes = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("duration_minutes must be an integer.") from exc
    if minutes < 1 or minutes > 480:
        raise ValueError("duration_minutes must be between 1 and 480.")
    return minutes


@app.route("/health", methods=["GET"])
def health_check():
    """Return service health status."""
    return jsonify({"status": "ok", "service": "gemini-4-sprints"}), 200


@app.route("/tasks", methods=["GET"])
def list_tasks():
    """List sprint tasks with optional status and priority query filters."""
    status = request.args.get("status")
    priority = request.args.get("priority")

    if status and status not in VALID_STATUSES:
        return jsonify({"error": f"Invalid status filter: {status}"}), 400
    if priority and priority not in VALID_PRIORITIES:
        return jsonify({"error": f"Invalid priority filter: {priority}"}), 400

    tasks = store.list(status=status, priority=priority)
    return jsonify({"tasks": tasks, "count": len(tasks)}), 200


@app.route("/tasks", methods=["POST"])
def create_task():
    """Create a new sprint task and optionally generate a dry-run calendar event."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    raw_title = payload.get("title", "")
    title = raw_title.strip() if isinstance(raw_title, str) else ""
    if not title:
        return jsonify({"error": "Task title is required."}), 400

    try:
        duration_minutes = _parse_duration(payload.get("duration_minutes", 45))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    priority = str(payload.get("priority", "medium")).strip().lower()
    if priority not in VALID_PRIORITIES:
        return jsonify(
            {"error": f"priority must be one of {sorted(VALID_PRIORITIES)}."}
        ), 400

    sync_calendar = bool(payload.get("sync_calendar", False))
    event_preview = None
    if sync_calendar:
        start_time = datetime.now(timezone.utc) + timedelta(hours=1)
        event_preview = schedule_task_event(
            title=title,
            start_time=start_time,
            duration_minutes=duration_minutes,
            dry_run=True,
        )

    task = store.create(
        title=title,
        duration_minutes=duration_minutes,
        priority=priority,
        calendar_event=event_preview,
    )
    return jsonify(task), 201


@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id: int):
    """Retrieve a single sprint task by ID."""
    task = store.get(task_id)
    if task is None:
        return jsonify({"error": "Task not found."}), 404
    return jsonify(task), 200


@app.route("/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id: int):
    """Update fields on an existing sprint task."""
    task = store.get(task_id)
    if task is None:
        return jsonify({"error": "Task not found."}), 404

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    if "title" in payload:
        title = payload["title"].strip() if isinstance(payload["title"], str) else ""
        if not title:
            return jsonify({"error": "Task title cannot be empty."}), 400
        task["title"] = title

    if "duration_minutes" in payload:
        try:
            task["duration_minutes"] = _parse_duration(payload["duration_minutes"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    if "priority" in payload:
        priority = str(payload["priority"]).strip().lower()
        if priority not in VALID_PRIORITIES:
            return jsonify(
                {"error": f"priority must be one of {sorted(VALID_PRIORITIES)}."}
            ), 400
        task["priority"] = priority

    if "status" in payload:
        status = str(payload["status"]).strip().lower()
        if status not in VALID_STATUSES:
            return jsonify(
                {"error": f"status must be one of {sorted(VALID_STATUSES)}."}
            ), 400
        task["status"] = status

    return jsonify(task), 200


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id: int):
    """Delete a sprint task by ID."""
    if not store.delete(task_id):
        return jsonify({"error": "Task not found."}), 404
    return jsonify({"deleted": True, "id": task_id}), 200


@app.route("/tasks/<int:task_id>/sync", methods=["POST"])
def sync_task_to_calendar(task_id: int):
    """Schedule an existing sprint task onto Google Calendar (dry-run by default)."""
    task = store.get(task_id)
    if task is None:
        return jsonify({"error": "Task not found."}), 404

    payload = request.get_json(silent=True) or {}
    dry_run = bool(payload.get("dry_run", True))
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)

    try:
        event_result = schedule_task_event(
            title=task["title"],
            start_time=start_time,
            duration_minutes=task["duration_minutes"],
            dry_run=dry_run,
        )
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 400

    task["calendar_event"] = event_result
    return jsonify(task), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, port=port)
