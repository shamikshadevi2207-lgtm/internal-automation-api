import os
import tempfile

# Use a fresh temporary SQLite database for this test module.
_fd, _db = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DATABASE_PATH"] = _db

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "healthy"


def test_task_create_list_update_delete():
    created = client.post("/tasks", json={"title": "Prepare weekly report", "owner": "Alex"})
    assert created.status_code == 201
    task_id = created.json()["id"]
    assert client.get("/tasks").status_code == 200
    updated = client.patch(f"/tasks/{task_id}", json={"status": "completed"})
    assert updated.json()["status"] == "completed"
    assert client.delete(f"/tasks/{task_id}").status_code == 204


def test_task_validation_and_not_found():
    assert client.post("/tasks", json={"title": "x"}).status_code == 422
    assert client.get("/tasks/999999").status_code == 404


def test_team_update_and_record():
    update = client.post("/updates", json={"author": "Sam", "message": "Daily sync completed"})
    assert update.status_code == 201
    assert client.get("/updates").json()[0]["author"] == "Sam"
    record = client.post("/records", json={"category": "asset", "name": "Laptop", "details": "Assigned to team"})
    assert record.status_code == 201
    assert client.get("/records").json()[0]["name"] == "Laptop"
