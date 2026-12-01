"""Small role-relevant projections; no private HR or knowledge data in widgets."""
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
import logging
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_, func, select
from app.models.customers import Client, FollowUp, Lead
from app.models.finance import Invoice, Payment, Subscription
from app.models.support import SupportTicket
from app.models.task import Task
from app.models.team import Attendance, Employee, LeaveRequest
from app.services.finance import posted_payment, subscription_status_expression
from app.services.operations import utc_bounds
from app.services.reports import count_if, encoded, finance_totals, metrics
from app.utils.business_time import business_today


def business_dashboard(db, user, permissions):
    today = business_today()
    now = datetime.now(timezone.utc)
    beginning, ending = utc_bounds(today, today)
    widgets = []
    tasks = []
    activity_error = None
    @contextmanager
    def section(key, title, href):
        first = len(widgets)
        try:
            with db.begin_nested():
                yield
        except SQLAlchemyError as failure:
            # Log only the error class, never SQL parameters or private record values.
            logging.getLogger(__name__).warning("Dashboard section %s failed: %s", key, type(failure).__name__)
            del widgets[first:]
            widgets.append({"key": key, "title": title, "href": href, "metrics": {}, "error": "Temporarily unavailable. Retry the dashboard."})
    def widget(key, title, href, values, note=None):
        widgets.append({"key": key, "title": title, "href": href, "metrics": values, "note": note})
    if "tasks.view" in permissions:
        with section('my_tasks', 'My tasks', '/tasks'):
            widget("my_tasks", "My tasks", f"/tasks?assigned_to={user.id}", metrics(db, Task, {"open": count_if(Task.status != "done"),
                "overdue": count_if(and_(Task.status != "done", Task.deadline < now)), "completed": count_if(Task.status == "done"), "due_today": count_if(and_(Task.status != "done", Task.deadline >= beginning, Task.deadline < ending))}, Task.assigned_to == user.id))
            tasks = [dict(row) for row in db.execute(select(Task.id, Task.title, Task.status, Task.priority, Task.deadline)
                .where(Task.assigned_to == user.id, Task.status != "done").order_by(Task.deadline.asc().nulls_last(), Task.id).limit(8)).mappings()]
            if "tasks.manage" in permissions:
                widget("tasks", "Workspace tasks", "/tasks", metrics(db, Task, {"open": count_if(Task.status != "done"), "overdue": count_if(and_(Task.status != "done", Task.deadline < now))}))
    if "support.view" in permissions:
        with section('support', 'Support queue', '/support'):
            widget("support", "Support queue", "/support", metrics(db, SupportTicket, {"open": func.count(), "urgent": count_if(SupportTicket.priority == "urgent"), "unassigned": count_if(SupportTicket.assigned_to.is_(None)), "assigned_to_me": count_if(SupportTicket.assigned_to == user.id)}, SupportTicket.status.not_in(["resolved", "closed"])))
    if "clients.view" in permissions:
        with section('clients', 'Clients', '/clients'):
            widget("clients", "Clients", "/clients", metrics(db, Client, {"active": count_if(Client.status == "active"), "new_this_month": count_if(Client.created_at >= utc_bounds(today.replace(day=1), today)[0])}))
    if "subscriptions.view" in permissions:
        with section('subscriptions', 'Subscriptions', '/subscriptions'):
            status = subscription_status_expression(today)
            widget("subscriptions", "Subscriptions", "/subscriptions", metrics(db, Subscription, {"expiring_in_30_days": count_if(and_(Subscription.status.in_(["trial", "active"]), Subscription.start_date <= today, Subscription.expiry_date.between(today, today + timedelta(days=30)))), "expired": count_if(status == "expired")}))
    if "billing.view" in permissions:
        with section('finance', 'Finance', '/invoices'):
            payments = dict(db.execute(select(Invoice.currency, func.sum(Payment.amount)).select_from(Payment).join(Invoice).where(posted_payment(), Payment.date.between(today.replace(day=1), today)).group_by(Invoice.currency)).all())
            for row in finance_totals(db, today.replace(day=1), today, today)["rows"]:
                currency = row.pop("currency")
                widget(f"finance_{currency}", f"Finance · {currency}", "/invoices", {**row, "paid_this_month": payments.get(currency, "0.00")}, "Current balances; posted payments only.")
    if "crm.view" in permissions:
        with section('crm', 'CRM follow-ups', '/crm'):
            values = metrics(db, FollowUp, {"followups_today": count_if(and_(FollowUp.due_at >= beginning, FollowUp.due_at < ending)), "overdue_followups": count_if(FollowUp.due_at < beginning)}, FollowUp.status == "pending")
            values.update(metrics(db, Lead, {"lead_followups_today": count_if(and_(Lead.next_follow_up >= beginning, Lead.next_follow_up < ending)), "open_leads": func.count()}, Lead.stage.not_in(["won", "lost"])))
            widget("crm", "CRM follow-ups", "/crm", values)
    if "attendance.manage" in permissions and "attendance.view" in permissions:
        with section('attendance', 'Team attendance', '/attendance'):
            widget("attendance", "Team attendance", "/attendance", metrics(db, Attendance, {"present_today": count_if(Attendance.status.in_(["present", "late"])), "late_today": count_if(Attendance.status == "late"), "open_sessions": count_if(and_(Attendance.check_in.is_not(None), Attendance.check_out.is_(None)))}, Attendance.date == today))
    if "leave.manage" in permissions and "leave.view" in permissions:
        with section('leave', 'Team leave', '/leave'):
            widget("leave", "Team leave", "/leave", metrics(db, LeaveRequest, {"on_leave_today": count_if(and_(LeaveRequest.status == "approved", LeaveRequest.start_date <= today, LeaveRequest.end_date >= today)), "awaiting_review": count_if(LeaveRequest.status == "pending")}, LeaveRequest.employee_id.in_(select(Employee.id).where(Employee.status.in_(["active", "probation"])))))
    # Reuse the same visibility checks as the product activity feed, including linked articles.
    from app.routers.platform import activities
    recent = []
    try:
        with db.begin_nested():
            recent = activities(entity_type=None, entity_id=None, offset=0, limit=8, db=db, user=user)["items"]
    except SQLAlchemyError as failure:
        logging.getLogger(__name__).warning("Dashboard activity failed: %s", type(failure).__name__)
        activity_error = "Recent activity is temporarily unavailable."
    return encoded({"business_date": today, "widgets": widgets, "activity_error": activity_error, "my_open_tasks": tasks,
        "recent_activity": [{"id": row.id, "entity_type": row.entity_type, "entity_id": row.entity_id, "action": row.action,
            "title": row.details.get("title") or f"{row.entity_type} #{row.entity_id}", "created_at": row.created_at} for row in recent]})
