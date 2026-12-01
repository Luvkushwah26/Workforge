"""Reauthorize retained notifications at read time, including linked documents."""
from sqlalchemy import func, or_, select
from app.auth.permissions import ENTITY_PERMISSIONS, effective_permissions
from app.models.platform import Notification
from app.services.visibility import restrict_entities


def visible_notifications(db, user):
    permissions = effective_permissions(db, user)
    mapping = {**ENTITY_PERMISSIONS, "attendance": "attendance.view",
               "attendance_correction": "attendance.view", "leave_request": "leave.view"}
    allowed = [kind for kind, permission in mapping.items() if permission in permissions]
    query = select(Notification).where(Notification.user_id == user.id, Notification.entity_type.in_(allowed))
    query = restrict_entities(query, Notification.entity_type, Notification.entity_id,
                              user, permissions, private_employee=True)
    # A document notification must satisfy the same referenced-entity policy as
    # its download. documents.view or uploader ownership alone is insufficient.
    from app.models.documents import Document
    from app.services.operations import document_visibility
    documents = document_visibility(select(Document.id), user, permissions)
    return query.where(or_(Notification.entity_type != "document", Notification.entity_id.in_(documents)))


def unread_count(db, query):
    return db.scalar(select(func.count()).select_from(query.where(Notification.is_read.is_(False)).subquery()))
