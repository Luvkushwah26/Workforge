def test_completed_task_cannot_gain_unfinished_dependency(client, headers, project):
    h = headers["admin"]
    tasks = client.post("/tasks/bulk", headers=h, json={"tasks": [
        {"title": "Done", "project_id": project.id, "status": "done"},
        {"title": "Blocker", "project_id": project.id}
    ]}).json()
    response = client.post(f"/tasks/{tasks[0]['id']}/dependencies", headers=h, json={"depends_on_id": tasks[1]["id"]})
    assert response.status_code == 409


def test_saved_filter_and_recurrence_response_are_populated(client, headers, project):
    h = headers["admin"]
    result = client.post("/task-filters", headers=h, json={"name": "Mine", "filters": {}})
    assert result.status_code == 201 and result.json()["id"] > 0
    task = client.post("/tasks/", headers=h, json={"title": "Repeat", "project_id": project.id}).json()
    result = client.put(f"/tasks/{task['id']}/recurrence", headers=h, json={"frequency": "daily", "next_at": "2026-12-01T00:00:00Z"})
    assert result.status_code == 200 and result.json()["task_id"] == task["id"]
