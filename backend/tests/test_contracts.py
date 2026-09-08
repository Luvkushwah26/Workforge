from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from app.auth.security import create_access_token, decode_access_token
from app.schemas.task import TaskCreate, TaskUpdate
from app.schemas.task_v2 import BulkTasks


def test_bulk_validation_identifies_invalid_row():
    with pytest.raises(ValidationError) as error:
        BulkTasks(tasks=[{"title": "Valid", "project_id": 1}, {"title": "", "project_id": 1}])
    assert error.value.errors()[0]["loc"] == ("tasks", 1, "title")


def test_task_update_rejects_null_required_fields():
    with pytest.raises(ValidationError):
        TaskUpdate(status=None)
    assert TaskUpdate(assigned_to=None).model_dump(exclude_unset=True) == {"assigned_to": None}


def test_jwt_round_trip_and_tamper_rejection():
    token = create_access_token({"sub": "42"})
    assert decode_access_token(token)["sub"] == "42"
    assert decode_access_token("invalid." + token) is None


def test_openapi_preserves_v1_and_adds_bulk():
    from app.main import app
    paths = app.openapi()["paths"]
    for path in ["/tasks/", "/tasks/{task_id}", "/tasks/{task_id}/comments", "/tasks/{task_id}/attachments", "/auth/login", "/tasks/bulk"]:
        assert path in paths
    assert "post" in paths["/tasks/bulk"] and "patch" in paths["/tasks/bulk"]
