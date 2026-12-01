"""Transactional event/outbox helpers; metadata must never include secrets."""
from fastapi.encoders import jsonable_encoder
from sqlalchemy.dialects.postgresql import insert

from app.models.platform import ActivityLog, AuditLog, Notification, UserPreference


def activity(db, actor, entity_type, entity_id, action, **details):
    row = ActivityLog(actor_id=actor.id if actor else None, entity_type=entity_type,
                      entity_id=entity_id, action=action, details=jsonable_encoder(details))
    db.add(row)
    db.flush()
    return row


def audit(db, actor, action, entity_type, entity_id=None, **details):
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, entity_type=entity_type,
                    entity_id=entity_id, details=jsonable_encoder(details)))


def notify(db, user_id, kind, title, message, entity_type, entity_id, dedupe_key):
    if not user_id:
        return
    preference = db.get(UserPreference, user_id)
    if preference and not preference.notifications_enabled:
        return
    db.execute(insert(Notification).values(user_id=user_id, type=kind, title=title,
        message=message, entity_type=entity_type, entity_id=entity_id, is_read=False,
        channel="in_app", dedupe_key=dedupe_key).on_conflict_do_nothing(
            constraint="uq_notification_dedupe"))
