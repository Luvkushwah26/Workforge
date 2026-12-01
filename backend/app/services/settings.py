"""Typed, allowlisted configuration; credentials are never part of this store API."""
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import func
from app.models.platform import ApplicationSetting
from app.schemas.operations import CompanySettings, ReminderSettings
from app.services.events import audit


def company_settings(db):
    row = db.get(ApplicationSetting, "company")
    return CompanySettings.model_validate(row.value if row else {}).model_dump(mode="json")


def reminder_settings(db):
    row = db.get(ApplicationSetting, "operations.reminders")
    return ReminderSettings.model_validate(row.value if row else {})


def save_setting(db, user, key, payload):
    # Callers select the key and schema; no arbitrary client-supplied setting keys.
    values = payload.model_dump(mode="json")
    db.execute(insert(ApplicationSetting).values(key=key, value=values, updated_by=user.id).on_conflict_do_update(
        index_elements=[ApplicationSetting.key], set_={"value": values, "updated_by": user.id, "updated_at": func.now()}))
    audit(db, user, "settings.updated", "setting", key=key, fields=sorted(values))
    return values
