"""One bounded, transaction-locked worker for recurrence and due notifications."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import String, cast, func, literal, or_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import lazyload

from app.config import settings
from app.models.customers import FollowUp, Lead
from app.models.finance import Invoice, Subscription
from app.models.operations import DueEventReceipt, JobRun
from app.models.platform import Notification, Permission, Role, RolePermission, UserPreference, UserRoleAssignment
from app.models.resources import Asset
from app.models.support import SupportTicket
from app.models.user import User
from app.services.finance import paid_expression
from app.services.recurrence import generate_due_tasks
from app.services.settings import reminder_settings

# Transaction advisory locks work with Neon transaction pooling; session locks do not.
JOB_LOCK = 870248103
MAX_RECIPIENTS = 1000


class RecipientCapacityError(RuntimeError):
    pass


def dispatch_due_events(db, now=None, limit=25):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or not 1 <= limit <= 100:
        raise ValueError("Use an aware timestamp and batch size 1–100")
    today = now.astimezone(ZoneInfo(settings.business_timezone)).date()
    policy = reminder_settings(db)
    if not policy.enabled:
        return {"reminders_disabled": True, "events": 0, "notifications": 0}
    summary = {"events": 0, "notifications": 0, "by_type": {}}
    recipients = {}
    def audience(permission):
        if permission not in recipients:
            extra = select(UserRoleAssignment.role_id).where(UserRoleAssignment.user_id == User.id).correlate(User)
            allowed = select(Role.id).join(RolePermission).join(Permission).where(Permission.code == permission,
                or_(Role.name == cast(User.role, String), Role.id.in_(extra))).correlate(User).exists()
            query = select(User.id).outerjoin(UserPreference, UserPreference.user_id == User.id).where(User.is_active == 1, allowed,
                or_(UserPreference.user_id.is_(None), UserPreference.notifications_enabled.is_(True))).order_by(User.id).limit(MAX_RECIPIENTS + 1)
            values = list(db.scalars(query))
            if len(values) > MAX_RECIPIENTS:
                raise RecipientCapacityError("Notification audience exceeds bounded worker capacity")
            recipients[permission] = values
        return recipients[permission]

    def process(model, entity, kind, permission, due, conditions, title, *, prefix=None, marker=None, assignee=None, target=None):
        # Construct and return the key in SQL so timestamp formatting stays stable across hosts.
        due_text = cast(func.extract("epoch", due), String) if getattr(due.type, "timezone", False) else cast(due, String)
        key = literal(prefix or f"{entity}:") + cast(model.id, String) + literal(f":{kind}:") + due_text
        query = select(model, key.label("event_key")).options(lazyload("*")).where(*conditions,
            ~select(DueEventReceipt.event_key).where(DueEventReceipt.event_key == key).exists())
        if marker is not None:
            query = query.where(marker.is_distinct_from(due))
        rows = db.execute(query.order_by(due, model.id).limit(limit).with_for_update(of=model, skip_locked=True)).all()
        permitted = audience(permission) if rows else []
        processed = 0
        for row, event_key in rows:
            recipient_ids = permitted
            if assignee:
                assigned = getattr(row, assignee)
                # An assigned user who lost access never receives the event. Remaining permitted staff may act.
                recipient_ids = [assigned] if assigned in permitted else permitted
            entity_type, entity_id = target(row) if target else (entity, row.id)
            receipt = db.execute(insert(DueEventReceipt).values(event_key=event_key, entity_type=entity_type, entity_id=entity_id, kind=kind)
                .on_conflict_do_nothing().returning(DueEventReceipt.event_key)).scalar_one_or_none()
            if receipt is None:
                continue
            if recipient_ids:
                values = [{"user_id": uid, "type": kind, "title": title, "message": f"{title}: {entity_type.replace('_', ' ')} #{entity_id}.",
                    "entity_type": entity_type, "entity_id": entity_id, "dedupe_key": event_key, "channel": "in_app", "is_read": False} for uid in recipient_ids]
                inserted = db.execute(insert(Notification).values(values).on_conflict_do_nothing(constraint="uq_notification_dedupe").returning(Notification.id)).all()
                summary["notifications"] += len(inserted)
            if marker is not None:
                setattr(row, marker.key, getattr(row, due.key))
            processed += 1
        summary["by_type"][kind] = processed
        summary["events"] += processed

    process(FollowUp, "crm_followup", "crm.followup", "crm.view", FollowUp.due_at, [FollowUp.status == "pending", FollowUp.due_at <= now], "CRM follow-up due",
        marker=FollowUp.reminder_sent_for, assignee="assigned_to", target=lambda row: ("lead", row.lead_id) if row.lead_id else ("opportunity", row.opportunity_id))
    process(Lead, "lead", "crm.lead_followup", "crm.view", Lead.next_follow_up, [Lead.next_follow_up <= now, Lead.stage.not_in(["won", "lost"])], "Lead follow-up due", marker=Lead.reminder_sent_for, assignee="assigned_to")
    support_open = [SupportTicket.status.not_in(["resolved", "closed"])]
    process(SupportTicket, "support_ticket", "support.sla_approaching", "support.view", SupportTicket.sla_due_at,
        [*support_open, SupportTicket.sla_due_at >= now, SupportTicket.sla_due_at <= now + timedelta(hours=policy.support_hours)], "Support SLA approaching", assignee="assigned_to")
    process(SupportTicket, "support_ticket", "support.sla_overdue", "support.view", SupportTicket.sla_due_at,
        [*support_open, SupportTicket.sla_due_at < now], "Support SLA overdue", assignee="assigned_to")
    subscription_active = [Subscription.status.in_(["trial", "active"]), Subscription.start_date <= today]
    process(Subscription, "subscription", "subscription.expiring", "subscriptions.view", Subscription.expiry_date,
        [*subscription_active, Subscription.expiry_date.between(today, today + timedelta(days=policy.subscription_days))], "Subscription expiring", marker=Subscription.reminder_sent_for)
    process(Subscription, "subscription", "subscription.expired", "subscriptions.view", Subscription.expiry_date,
        [*subscription_active, Subscription.expiry_date < today], "Subscription expired")
    unpaid = [Invoice.state == "issued", paid_expression() < Invoice.total]
    process(Invoice, "invoice", "invoice.due", "billing.view", Invoice.due_date,
        [*unpaid, Invoice.due_date.between(today, today + timedelta(days=policy.invoice_days))], "Invoice payment due")
    process(Invoice, "invoice", "invoice.overdue", "billing.view", Invoice.due_date,
        [*unpaid, Invoice.due_date < today], "Invoice overdue", marker=Invoice.overdue_notified_for)
    process(Asset, "asset", "asset.renewal", "assets.view", Asset.expiry_date,
        [Asset.status.not_in(["retired", "lost"]), Asset.expiry_date.between(today, today + timedelta(days=policy.asset_days))], "Asset renewal approaching")
    return summary


def run_jobs(session_factory, now=None, limit=25):
    """Durable run status survives a failed work transaction; no exception payload is logged."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or not 1 <= limit <= 100:
        raise ValueError("Use an aware timestamp and batch size 1–100")
    with session_factory.begin() as db:
        run = JobRun(status="running", started_at=now, summary={"batch_limit": limit})
        db.add(run); db.flush(); run_id = run.id
    try:
        with session_factory.begin() as db:
            run = db.get(JobRun, run_id)
            if not db.scalar(select(func.pg_try_advisory_xact_lock(JOB_LOCK))):
                run.status = "skipped"
                run.summary = {"reason": "another_run_active"}
            else:
                # A stopped process releases its transaction lock. Old run rows stay auditable.
                stale = db.scalars(select(JobRun).where(JobRun.id != run_id, JobRun.status == "running", JobRun.started_at < now - timedelta(hours=2)).limit(100)).all()
                for previous in stale:
                    previous.status = "interrupted"; previous.finished_at = now; previous.error_code = "ProcessInterrupted"
                db.execute(text("SET LOCAL statement_timeout = '60s'"))
                summary = dispatch_due_events(db, now, limit)
                summary["recurring_tasks"] = generate_due_tasks(db, now=now)
                summary["batch_limit"] = limit
                run.status = "completed"; run.summary = summary
            run.finished_at = datetime.now(timezone.utc)
            result = {"id": run_id, "status": run.status, "summary": run.summary}
        return result
    except Exception as failure:
        code = type(failure).__name__[:100]
        with session_factory.begin() as db:
            run = db.get(JobRun, run_id)
            run.status = "failed"; run.finished_at = datetime.now(timezone.utc); run.error_code = code
        return {"id": run_id, "status": "failed", "error_code": code}
