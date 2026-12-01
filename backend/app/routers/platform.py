from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.permissions import ENTITY_PERMISSIONS, effective_permissions, require_permission
from app.database import get_db
from app.models.platform import ActivityLog, AuditLog, Notification, Permission, Role, RolePermission, UserPreference, UserRoleAssignment
from app.models.user import User
from app.schemas.platform import Preferences, RoleAssignments, RoleInput
from app.services.events import audit
from app.services.visibility import restrict_entities
from app.services.notifications import visible_notifications, unread_count

router = APIRouter(tags=["platform"])


@router.get("/directory/users")
def directory_users(search: str = Query("", max_length=100), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(User.id, User.name).where(User.is_active == 1, User.name.ilike(f"%{search}%"))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    return {"items": [dict(row) for row in db.execute(query.order_by(User.name, User.id).offset(offset).limit(limit)).mappings()], "total": total, "offset": offset, "limit": limit}


def page(query, db, offset, limit):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return {"items": db.scalars(query.offset(offset).limit(limit)).all(), "total": total, "offset": offset, "limit": limit}


@router.get("/auth/permissions")
def my_permissions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return sorted(effective_permissions(db, user))


@router.get("/preferences", response_model=Preferences)
def preferences(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.get(UserPreference, user.id) or Preferences()


@router.put("/preferences", response_model=Preferences)
def update_preferences(payload: Preferences, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.get(UserPreference, user.id)
    if row is None:
        row = UserPreference(user_id=user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    return row


@router.get("/notifications")
def notifications(offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
                  db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = visible_notifications(db, user)
    result = page(query.order_by(Notification.id.desc()), db, offset, limit)
    result["unread_count"] = unread_count(db, query)
    return result


@router.post("/notifications/read-all")
def read_all(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = visible_notifications(db, user).with_only_columns(Notification.id)
    db.query(Notification).filter(Notification.id.in_(ids), Notification.is_read.is_(False)).update({"is_read": True}, synchronize_session=False)
    db.commit()
    return {"ok": True}


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.scalar(visible_notifications(db, user).where(Notification.id == notification_id))
    if row is None:
        raise HTTPException(404, "Notification not found")
    row.is_read = True
    db.commit()
    return {"ok": True}


@router.get("/activity")
def activities(entity_type: str | None = None, entity_id: int | None = None, actor_id: int | None = None,
               offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
               db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    permissions = effective_permissions(db, user)
    allowed = [entity for entity, permission in ENTITY_PERMISSIONS.items() if permission in permissions]
    if "attendance.view" in permissions:
        allowed.extend(["attendance", "attendance_correction"])
    if "leave.view" in permissions:
        allowed.append("leave_request")
    query = select(ActivityLog).where(ActivityLog.entity_type.in_(allowed))
    query = restrict_entities(query, ActivityLog.entity_type, ActivityLog.entity_id, user, permissions, private_employee=True)
    from app.models.resources import KnowledgeArticle
    from app.services.resources import article_visibility
    article_id = ActivityLog.details["article_id"].as_integer()
    query = query.where(or_(article_id.is_(None), article_id.in_(select(KnowledgeArticle.id).where(article_visibility(user, permissions)))))
    if entity_type:
        query = query.where(ActivityLog.entity_type == entity_type)
    if entity_id is not None:
        query = query.where(ActivityLog.entity_id == entity_id)
    if isinstance(actor_id, int):
        query = query.where(ActivityLog.actor_id == actor_id)
    return page(query.order_by(ActivityLog.id.desc()), db, offset, limit)


@router.get("/audit")
def audit_history(offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
                  db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    return page(select(AuditLog).order_by(AuditLog.id.desc()), db, offset, limit)


@router.get("/roles")
def roles(db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    rows = db.scalars(select(Role).order_by(Role.name)).all()
    mappings = db.execute(select(RolePermission.role_id, Permission.code).join(Permission)).all()
    return {"roles": [{"id": r.id, "name": r.name, "description": r.description, "is_system": r.is_system,
                       "permissions": [code for role_id, code in mappings if role_id == r.id]} for r in rows],
            "permissions": db.scalars(select(Permission.code).order_by(Permission.code)).all()}


@router.post("/roles", status_code=201)
def create_role(payload: RoleInput, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    if db.scalar(select(Role.id).where(Role.name == payload.name)):
        raise HTTPException(409, "Role name already exists")
    permissions = db.scalars(select(Permission).where(Permission.code.in_(payload.permissions))).all()
    if len(permissions) != len(set(payload.permissions)):
        raise HTTPException(422, "Unknown permission")
    row = Role(name=payload.name, description=payload.description)
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Role name already exists") from None
    for permission in permissions:
        db.add(RolePermission(role_id=row.id, permission_id=permission.id))
    audit(db, user, "role.created", "role", row.id, permissions=payload.permissions)
    db.commit()
    return {"id": row.id, "name": row.name}


@router.put("/users/{user_id}/roles")
def assign_roles(user_id: int, payload: RoleAssignments, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    if not db.scalar(select(User).where(User.id == user_id).with_for_update()):
        raise HTTPException(404, "User not found")
    ids = set(payload.role_ids)
    if len(db.scalars(select(Role.id).where(Role.id.in_(ids))).all()) != len(ids):
        raise HTTPException(422, "Unknown role")
    db.query(UserRoleAssignment).filter(UserRoleAssignment.user_id == user_id).delete()
    for role_id in ids:
        db.add(UserRoleAssignment(user_id=user_id, role_id=role_id))
    audit(db, user, "roles.assigned", "user", user_id, role_ids=sorted(ids))
    db.commit()
    return {"ok": True}


@router.get("/users/{user_id}/roles")
def assigned_roles(user_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found")
    return {"user_id": target.id, "name": target.name, "legacy_role": target.role.value,
        "role_ids": list(db.scalars(select(UserRoleAssignment.role_id).where(UserRoleAssignment.user_id == target.id)))}


@router.put("/roles/{role_id}")
def edit_role(role_id: int, payload: RoleInput, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    role = db.scalar(select(Role).where(Role.id == role_id).with_for_update())
    if not role:
        raise HTTPException(404, "Role not found")
    if role.is_system:
        raise HTTPException(409, "Default compatibility roles are fixed; edit an additional custom role")
    permissions = list(db.scalars(select(Permission).where(Permission.code.in_(payload.permissions))))
    if len(permissions) != len(set(payload.permissions)):
        raise HTTPException(422, "Unknown permission")
    if db.scalar(select(Role.id).where(Role.id != role_id, Role.name == payload.name)):
        raise HTTPException(409, "Role name already exists")
    before = list(db.scalars(select(Permission.code).join(RolePermission).where(RolePermission.role_id == role_id)))
    role.name, role.description = payload.name, payload.description
    db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()
    db.add_all([RolePermission(role_id=role_id, permission_id=permission.id) for permission in permissions])
    audit(db, user, "role.updated", "role", role.id, before=before, after=sorted(set(payload.permissions)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Role changed concurrently; refresh and retry") from None
    return {"id": role.id, "name": role.name}
