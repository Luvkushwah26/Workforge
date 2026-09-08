import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import select, func, text
from fastapi.testclient import TestClient

from app.utils.migrations import alembic_config, require_schema_current
from app.models.platform import Role, Permission, RolePermission
from app.models.category import Category
from app.models.task_v2 import TaskTemplate


def test_startup_at_head_and_outdated_schema(db_engine, monkeypatch):
    import app.main as main_module
    config = alembic_config()
    with db_engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001_v1")
    monkeypatch.setattr(main_module, "engine", db_engine)
    with pytest.raises(RuntimeError, match="Database migration required"):
        with TestClient(main_module.app):
            pass
    with db_engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    require_schema_current(db_engine)
    with TestClient(main_module.app) as client:
        assert client.get("/health").status_code == 200


def test_seeds_are_unique_and_upgrading_head_again_is_noop(db, migrated_engine):
    models = [Role, Permission, RolePermission, Category, TaskTemplate]
    before = [db.scalar(select(func.count()).select_from(model)) for model in models]
    assert before[0] == 3 and before[3] == 6 and before[4] == 4
    db.rollback()
    with migrated_engine.begin() as connection:
        config = alembic_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        assert MigrationContext.configure(connection).get_current_revision() == ScriptDirectory.from_config(config).get_current_head()
    after = [db.scalar(select(func.count()).select_from(model)) for model in models]
    assert before == after


def test_task_extensions_and_v1_roles(client, headers, users, project):
    for role in ["admin", "manager", "member"]:
        h = headers[role]
        login = client.post("/auth/login", data={"username": role, "password": "test-password-123"})
        assert login.status_code == 200, login.text
        assert client.get("/tasks/", headers=h).status_code == 200
        created = client.post("/tasks/", headers=h, json={"title": f"Smoke {role}", "project_id": project.id})
        assert created.status_code == 201, created.text
        task_id = created.json()["id"]
        assert client.put(f"/tasks/{task_id}", headers=h, json={"priority": "high"}).status_code == 200
        assert client.post(f"/tasks/{task_id}/comments", headers=h, json={"content": "Synthetic test comment"}).status_code == 201
        assert client.put(f"/tasks/{task_id}/checklist", headers=h, json={"items": [{"title": "Verify", "completed": True}]}).status_code == 200
        assert client.put(f"/tasks/{task_id}/watch", headers=h).status_code == 200
        assert client.put(f"/tasks/{task_id}/tags", headers=h, json={"names": ["smoke", role]}).status_code == 200
        details = client.get(f"/tasks/{task_id}/details", headers=h)
        assert details.status_code == 200, details.text
        assert details.json()["progress"]["completed"] == 1
        assert client.post("/task-filters", headers=h, json={"name": "Smoke", "filters": {"priority": "high"}}).status_code == 201
        assert client.get("/notifications", headers=h).status_code == 200
        assert client.put("/preferences", headers=h, json={"theme": "dark", "accent": "purple"}).status_code == 200
    assert client.post("/projects/", headers=headers["member"], json={"name": "Denied"}).status_code == 403
    assert client.post("/categories/", headers=headers["manager"], json={"name": "Denied"}).status_code == 403
    assert client.get("/roles", headers=headers["member"]).status_code == 403
