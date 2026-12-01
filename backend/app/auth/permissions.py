from fastapi import Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.platform import Permission, Role, RolePermission, UserRoleAssignment
from app.models.user import User


def effective_permissions(db, user):
    roles = select(UserRoleAssignment.role_id).where(UserRoleAssignment.user_id == user.id)
    return set(db.scalars(select(Permission.code).join(RolePermission).join(Role).where(
        or_(Role.name == user.role.value, Role.id.in_(roles)))).all())


def ensure_permission(db, user, code):
    if code not in effective_permissions(db, user):
        raise HTTPException(403, f"Permission required: {code}")


def require_permission(code):
    def checker(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
        ensure_permission(db, user, code)
        return user
    return checker


ENTITY_PERMISSIONS = {
    "task": "tasks.view", "project": "projects.view", "client": "clients.view",
    "lead": "crm.view", "opportunity": "crm.view", "support_ticket": "support.view", "subscription": "subscriptions.view",
    "invoice": "billing.view", "payment": "billing.view", "expense": "expenses.view",
    "employee": "employees.view", "leave_request": "leave.manage", "attendance": "attendance.manage",
    "attendance_correction": "attendance.manage",
    "knowledge_article": "knowledge.view", "document": "documents.view", "asset": "assets.view",
}
