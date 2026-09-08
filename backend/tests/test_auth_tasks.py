from sqlalchemy import func, select
from app.models.task import Task
from app.models.platform import ActivityLog, Notification


def test_login_and_invalid_token(client, users):
    assert client.post("/auth/login", data={"username": "member", "password": "incorrect"}).status_code == 401
    token = client.post("/auth/login", data={"username": "member", "password": "test-password-123"}).json()["access_token"]
    assert client.get("/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 200
    assert client.get("/tasks/").status_code == 401


def test_bulk_rows_create_independent_events_and_notifications(client, db, headers, users, project):
    response = client.post("/tasks/bulk", headers=headers["admin"], json={"tasks": [
        {"title": "First", "project_id": project.id, "assigned_to": users["member"].id},
        {"title": "Second", "project_id": project.id, "priority": "high", "assigned_to": users["manager"].id},
    ]})
    assert response.status_code == 201, response.text
    assert response.json()[0]["id"] != response.json()[1]["id"]
    assert db.scalar(select(func.count(ActivityLog.id))) == 2
    assert db.scalar(select(func.count(Notification.id))) == 2


def test_invalid_batch_rolls_back_with_row_error(client, db, headers, project):
    response = client.post("/tasks/bulk", headers=headers["admin"], json={"tasks": [
        {"title": "Valid", "project_id": project.id}, {"title": "Bad", "project_id": 999999},
    ]})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "tasks", 1, "project_id"]
    assert db.scalar(select(func.count(Task.id))) == 0


def test_member_cannot_edit_unrelated_task(client, headers, project):
    created = client.post("/tasks/", headers=headers["admin"], json={"title": "Owned", "project_id": project.id})
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]
    assert client.put(f"/tasks/{task_id}", headers=headers["member"], json={"title": "Hijack"}).status_code == 403
    assert client.get("/roles", headers=headers["member"]).status_code == 403


def test_dependencies_prevent_cycle_and_block_completion(client, headers, project):
    tasks = client.post("/tasks/bulk", headers=headers["admin"], json={"tasks": [
        {"title": "A", "project_id": project.id}, {"title": "B", "project_id": project.id}
    ]}).json()
    a, b = [task["id"] for task in tasks]
    assert client.post(f"/tasks/{a}/dependencies", headers=headers["admin"], json={"depends_on_id": b}).status_code == 201
    assert client.post(f"/tasks/{b}/dependencies", headers=headers["admin"], json={"depends_on_id": a}).status_code == 409
    assert client.put(f"/tasks/{a}", headers=headers["admin"], json={"status": "done"}).status_code == 409


def test_preferences_and_notifications_are_per_user(client, headers):
    assert client.put("/preferences", headers=headers["member"], json={"theme": "light", "accent": "blue"}).status_code == 200
    assert client.get("/preferences", headers=headers["admin"]).json()["theme"] == "system"
    assert client.post("/notifications/999/read", headers=headers["member"]).status_code == 404
