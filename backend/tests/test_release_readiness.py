"""Release regressions: retained-content privacy and V1 compatibility boundaries."""
import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
import jwt
from sqlalchemy import select
from app.auth.security import create_access_token, decode_access_token
from app.config import settings
from app.models.platform import ActivityLog, AuditLog, Notification, Permission, Role, RolePermission
from test_operations import operation_rows  # Reuse synthetic cross-module fixture.


def test_jwt_legacy_hmac_compatibility_and_invalid_claims():
    # V1 HS256 wire format stays valid after replacing the JOSE implementation.
    encode = lambda value: base64.urlsafe_b64encode(value).rstrip(b"=")
    header = encode(b'{"alg":"HS256","typ":"JWT"}')
    body = encode(json.dumps({"sub": "42", "exp": int((datetime.now(timezone.utc) + timedelta(minutes=1)).timestamp())}).encode())
    message = header + b"." + body
    token = (message + b"." + encode(hmac.new(settings.secret_key.encode(), message, hashlib.sha256).digest())).decode()
    assert decode_access_token(token)["sub"] == "42"
    for claims in [{"sub": "42"}, {"exp": 9999999999}, {"sub": "42", "exp": 1}]:
        assert decode_access_token(jwt.encode(claims, settings.secret_key, algorithm="HS256")) is None
    assert decode_access_token(jwt.encode({"sub": "42", "exp": 9999999999}, "", algorithm="none")) is None
    assert decode_access_token("a" * 8193) is None


def test_request_body_limit_checks_declared_and_streamed_bytes():
    from fastapi import FastAPI, Request
    from fastapi.testclient import TestClient
    from app.utils.request_limits import RequestBodyLimit
    app = FastAPI()
    app.add_middleware(RequestBodyLimit, max_bytes=8)
    @app.post("/")
    async def body(request: Request):
        return {"size": len(await request.body())}
    with TestClient(app) as client:
        assert client.post("/", content=b"12345678").json() == {"size": 8}
        assert client.post("/", content=b"123456789").status_code == 413
        assert client.post("/", content=iter([b"1234", b"56789"])).status_code == 413
        assert client.post("/", content=b"1", headers={"Content-Length": "-1"}).status_code == 400


def test_notification_history_rechecks_entity_and_document_access(client, headers, users, operation_rows, db):
    ids = {}
    for kind, target, key in [("task", operation_rows["task"].id, "task"),
                              ("employee", operation_rows["another"].id, "hr"),
                              ("knowledge_article", operation_rows["article"].id, "draft"),
                              ("leave_request", operation_rows["leaves"][0].id, "own_leave"),
                              ("leave_request", operation_rows["leaves"][1].id, "other_leave"),
                              ("document", operation_rows["documents"][1].id, "private_document")]:
        row = Notification(user_id=users["member"].id, type="release.test", title=key, message=key,
                           entity_type=kind, entity_id=target, dedupe_key=key)
        db.add(row); db.flush(); ids[key] = row.id
    db.commit()
    response = client.get("/notifications", headers=headers["member"]).json()
    assert {row["title"] for row in response["items"]} == {"task", "own_leave"}
    assert response["total"] == response["unread_count"] == 2
    assert client.post(f"/notifications/{ids['private_document']}/read", headers=headers["member"]).status_code == 404
    role = db.scalar(select(Role.id).where(Role.name == "member"))
    permission = db.scalar(select(Permission.id).where(Permission.code == "tasks.view"))
    db.query(RolePermission).filter_by(role_id=role, permission_id=permission).delete(); db.commit()
    response = client.get("/notifications", headers=headers["member"]).json()
    assert [row["title"] for row in response["items"]] == ["own_leave"]
    assert response["unread_count"] == 1
    assert client.post(f"/notifications/{ids['task']}/read", headers=headers["member"]).status_code == 404
    assert client.post("/notifications/read-all", headers=headers["member"]).status_code == 200
    db.expire_all()
    assert db.get(Notification, ids["own_leave"]).is_read
    assert not db.get(Notification, ids["task"]).is_read  # Retained, not destroyed or marked via hidden IDs.


def test_project_search_navigation_legacy_roles_and_dynamic_revocation(client, headers, users, project, db):
    group = client.get("/search?q=V2&resource=project", headers=headers["member"]).json()["groups"][0]
    assert group["items"][0]["href"] == f"/projects?project_id={project.id}"
    result = client.get(f"/projects/?project_id={project.id}&limit=1", headers=headers["member"])
    assert len(result.json()) == 1 and result.headers["x-total-count"] == "1"
    assert client.put(f"/projects/{project.id}", headers=headers["member"], json={"name": "Denied"}).status_code == 403
    changed = client.put(f"/projects/{project.id}", headers=headers["manager"], json={"name": "Reviewed project"})
    assert changed.status_code == 200, changed.text
    event = db.scalar(select(ActivityLog).where(ActivityLog.entity_type == "project", ActivityLog.entity_id == project.id))
    assert event.action == "updated" and event.actor_id == users["manager"].id
    assert client.put(f"/projects/{project.id}", headers=headers["manager"], json={"name": None}).status_code == 422
    assert client.delete(f"/projects/{project.id}", headers=headers["manager"]).status_code == 403
    role = db.scalar(select(Role.id).where(Role.name == "manager"))
    permissions = select(Permission.id).where(Permission.code.in_(["projects.view", "projects.edit"]))
    db.query(RolePermission).filter(RolePermission.role_id == role, RolePermission.permission_id.in_(permissions)).delete(synchronize_session=False); db.commit()
    assert client.get("/projects/", headers=headers["manager"]).status_code == 403
    assert client.get(f"/projects/{project.id}", headers=headers["manager"]).status_code == 403
    assert client.put(f"/projects/{project.id}", headers=headers["manager"], json={"name": "Denied"}).status_code == 403


def test_user_validation_conflicts_role_audits_and_profile_activity(client, headers, users, project, db):
    member_id = users["member"].id
    assert client.patch("/users/me", headers=headers["member"], json={"name": None}).status_code == 422
    assert client.patch("/users/me", headers=headers["member"], json={"email": users["admin"].email}).status_code == 409
    assert client.patch("/users/me", headers=headers["member"], json={"role": "admin", "name": "Member updated"}).status_code == 200
    assert db.get(type(users["member"]), member_id).role.value == "member"
    response = client.put(f"/users/{member_id}", headers=headers["admin"], json={"role": "manager"})
    assert response.status_code == 200, response.text
    change = db.scalar(select(AuditLog).where(AuditLog.action == "user.updated", AuditLog.entity_id == member_id))
    assert change.details["before_role"] == "member" and change.details["after_role"] == "manager"
    assert not any(key in json.dumps(change.details) for key in ["password", "token", "secret"])
    db.add_all([ActivityLog(actor_id=member_id, entity_type="task", entity_id=1, action="own", details={}), ActivityLog(actor_id=users["admin"].id, entity_type="task", entity_id=1, action="other", details={})]); db.commit()
    activity = client.get(f"/activity?actor_id={member_id}&limit=1", headers=headers["member"]).json()
    assert activity["total"] == 1 and activity["items"][0]["action"] == "own"
    huge_id = create_access_token({"sub": "99999999999999999999999"})
    assert client.get("/auth/me", headers={"Authorization": "Bearer " + huge_id}).status_code == 401


def test_legacy_catalog_audits_and_conflicts_are_clean(client, headers, project, db):
    category = client.post("/categories/", headers=headers["admin"], json={"name": "Audited category"})
    assert category.status_code == 201, category.text
    category_id = category.json()["id"]
    assert client.delete(f"/categories/{category_id}", headers=headers["manager"]).status_code == 403
    assert client.delete(f"/categories/{category_id}", headers=headers["admin"]).status_code == 204
    assert set(db.scalars(select(AuditLog.action).where(AuditLog.entity_type == "category", AuditLog.entity_id == category_id))) == {"category.created", "category.deleted"}
    another = client.post("/projects/", headers=headers["manager"], json={"name": "Other unique project"})
    assert another.status_code == 201
    duplicate = client.put(f"/projects/{another.json()['id']}", headers=headers["manager"], json={"name": project.name})
    assert duplicate.status_code == 409, duplicate.text
    assert client.get(f"/projects/{another.json()['id']}", headers=headers["manager"]).json()["name"] == "Other unique project"


def test_templates_tags_and_paginated_comment_authors(client, headers, users, project, db):
    from app.models.task_v2 import TaskTemplate
    payload = {"name": "Release reusable setup", "tasks": [{"title": "Configure", "priority": "high"}, {"title": "Review", "project_id": project.id}]}
    created = client.post("/task-templates", headers=headers["member"], json=payload)
    assert created.status_code == 201, created.text
    template_id = created.json()["id"]
    assert created.json()["tasks"][0]["project_id"] is None
    assert client.put(f"/task-templates/{template_id}", headers=headers["manager"], json=payload).status_code == 403
    payload["tasks"][0]["title"] = "Changed setup"
    assert client.put(f"/task-templates/{template_id}", headers=headers["member"], json=payload).status_code == 200
    invalid = {**payload, "tasks": [{"title": "Invalid project", "project_id": 2147483647}]}
    assert client.put(f"/task-templates/{template_id}", headers=headers["member"], json=invalid).status_code == 422
    assert db.get(TaskTemplate, template_id).tasks[0]["title"] == "Changed setup"
    tasks = [{**row, "project_id": row.get("project_id") or project.id} for row in payload["tasks"]]
    created_tasks = client.post("/tasks/bulk", headers=headers["member"], json={"tasks": tasks}).json()
    task_id = created_tasks[0]["id"]
    assert client.put(f"/tasks/{task_id}/tags", headers=headers["member"], json={"names": ["Release", "release"]}).status_code == 200
    tagged = client.get("/tasks/?tag=RELEASE&limit=1", headers=headers["member"])
    assert tagged.headers["x-total-count"] == "1" and tagged.json()[0]["id"] == task_id
    filter_input = {"name": "Release filter", "filters": {"tag": "release"}}
    first = client.post("/task-filters", headers=headers["member"], json=filter_input).json()
    second = client.post("/task-filters", headers=headers["member"], json=filter_input).json()
    assert first["id"] == second["id"]
    for body in ["First message", "Second message"]:
        assert client.post(f"/tasks/{task_id}/comments", headers=headers["member"], json={"content": body}).status_code == 201
    comments = client.get(f"/tasks/{task_id}/comments?offset=1&limit=1", headers=headers["member"]).json()
    assert len(comments) == 1 and comments[0]["content"] == "Second message" and comments[0]["author_name"] == "member"
    assert client.delete(f"/task-templates/{template_id}", headers=headers["member"]).status_code == 204
    assert client.get(f"/tasks/{task_id}", headers=headers["member"]).status_code == 200


def test_account_deactivation_retains_history_and_revokes_existing_token(client, headers, users, db):
    from app.models.user import User
    member_id = users["member"].id
    assert client.patch("/users/me", headers=headers["member"], json={"is_active": 0}).status_code == 200
    assert db.get(User, member_id).is_active == 1
    assert client.put(f"/users/{users['admin'].id}", headers=headers["admin"], json={"is_active": 0}).status_code == 409
    assert client.put(f"/users/{member_id}", headers=headers["admin"], json={"is_active": 0}).status_code == 200
    assert client.get("/auth/me", headers=headers["member"]).status_code == 401
    assert db.get(User, member_id) is not None
    assert client.put(f"/users/{member_id}", headers=headers["admin"], json={"is_active": 1}).status_code == 200
    assert client.get("/auth/me", headers=headers["member"]).status_code == 200


def test_m8_to_release_indexes_preserves_legacy_comments_and_files(db_engine):
    from alembic import command
    from alembic.migration import MigrationContext
    from sqlalchemy import inspect, text
    from app.utils.migrations import alembic_config
    with db_engine.begin() as connection:
        config = alembic_config(); config.attributes["connection"] = connection
        command.upgrade(config, "0008_company_settings")
        connection.execute(text("INSERT INTO users(id,name,username,email,hashed_password,role) VALUES (77,'Synthetic','release','release@example.com','unused','member')"))
        connection.execute(text("INSERT INTO projects(id,name,created_by) VALUES (77,'Synthetic',77)"))
        connection.execute(text("INSERT INTO tasks(id,title,project_id,created_by,priority,status) VALUES (77,'Synthetic',77,77,'medium','todo')"))
        connection.execute(text("INSERT INTO comments(id,task_id,user_id,content) VALUES (77,77,77,'Retained comment')"))
        connection.execute(text("INSERT INTO attachments(id,task_id,uploaded_by,stored_filename,original_filename) VALUES (77,77,77,'retained.txt','Original.txt')"))
        before = {name: connection.execute(text(f"SELECT * FROM {name} ORDER BY id")).all() for name in ['users','projects','tasks','comments','attachments']}
        command.upgrade(config, "head")
        assert MigrationContext.configure(connection).get_current_revision() == "0009_release_indexes"
        for name, rows in before.items():
            assert connection.execute(text(f"SELECT * FROM {name} ORDER BY id")).all() == rows
        assert "ix_comments_task_created" in {row["name"] for row in inspect(connection).get_indexes("comments")}
        assert "ix_attachments_task_id" in {row["name"] for row in inspect(connection).get_indexes("attachments")}
