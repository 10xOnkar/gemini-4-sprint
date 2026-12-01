"""Unit tests for the Gemini 4 Sprints Flask API and Google Calendar sync."""

from datetime import datetime, timezone
import pytest
from app import app, store
from calendar_sync import schedule_task_event


@pytest.fixture(autouse=True)
def clear_store():
    store.reset()
    yield
    store.reset()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "service": "gemini-4-sprints"}


def test_create_and_list_tasks_with_dry_run_sync(client):
    resp = client.post(
        "/tasks",
        json={
            "title": "Implement evaluation benchmark",
            "duration_minutes": 60,
            "priority": "high",
            "sync_calendar": True,
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["id"] == 1
    assert data["priority"] == "high"
    assert data["calendar_event"]["mode"] == "dry_run"
    assert data["calendar_event"]["synced"] is False

    list_resp = client.get("/tasks?priority=high")
    assert list_resp.status_code == 200
    assert list_resp.get_json()["count"] == 1


def test_create_task_validation_errors(client):
    assert client.post("/tasks", data="not-json").status_code == 400
    assert client.post("/tasks", json={"title": "   "}).status_code == 400
    assert (
        client.post("/tasks", json={"title": "Test", "duration_minutes": -5}).status_code
        == 400
    )
    assert (
        client.post("/tasks", json={"title": "Test", "priority": "urgent"}).status_code
        == 400
    )


def test_update_sync_and_delete_task(client):
    created = client.post("/tasks", json={"title": "Write unit tests"}).get_json()
    task_id = created["id"]

    patch_resp = client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress", "priority": "high"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.get_json()["status"] == "in_progress"

    sync_resp = client.post(f"/tasks/{task_id}/sync", json={"dry_run": True})
    assert sync_resp.status_code == 200
    assert sync_resp.get_json()["calendar_event"]["mode"] == "dry_run"

    del_resp = client.delete(f"/tasks/{task_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/tasks/{task_id}").status_code == 404


def test_schedule_task_event_live_requires_credentials(tmp_path):
    missing_creds = tmp_path / "missing_credentials.json"
    with pytest.raises(FileNotFoundError):
        schedule_task_event(
            title="Live sync test",
            start_time=datetime.now(timezone.utc),
            dry_run=False,
            credentials_path=str(missing_creds),
        )
