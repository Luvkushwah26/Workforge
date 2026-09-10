"""Permission-scoped SQL aggregates. Money stays Decimal until string serialization."""
import csv
import io
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import Date, String, and_, cast, func, literal, or_, select

from app.config import settings
from app.models.customers import Client, ClientInstallation, FollowUp, Lead, Opportunity, Product
from app.models.finance import Expense, Invoice, Payment, Subscription
from app.models.platform import ActivityLog
from app.models.support import SupportCategory, SupportTicket
from app.models.task import Task
from app.models.team import Attendance, Employee, LeaveRequest, LeaveType
from app.models.user import User
from app.services.finance import posted_payment, subscription_status_expression
from app.services.operations import utc_bounds
from app.utils.business_time import business_today

REPORT_PERMISSIONS = {"tasks": "tasks.view", "support": "support.view", "clients": "clients.view", "crm": "crm.view",
    "subscriptions": "subscriptions.view", "finance": "billing.view", "expenses": "expenses.view",
    "attendance": "attendance.view", "leave": "leave.view"}


def encoded(value):
    return jsonable_encoder(value, custom_encoder={Decimal: lambda number: format(number, "f")})


def count_if(condition):
    return func.count().filter(condition)


def metrics(db, model, values, *conditions):
    return dict(db.execute(select(*[expr.label(key) for key, expr in values.items()]).select_from(model).where(*conditions)).mappings().one())


def table(db, query, limit=100):
    rows = db.execute(query.limit(limit + 1)).mappings().all()
    return {"rows": [dict(row) for row in rows[:limit]], "truncated": len(rows) > limit, "limit": limit}


def distribution(db, model, column, *conditions):
    return table(db, select(column.label("label"), func.count().label("count")).select_from(model).where(*conditions).group_by(column).order_by(func.count().desc(), column))


def invoice_balances():
    paid = select(Payment.invoice_id, func.sum(Payment.amount).label("paid")).where(posted_payment()).group_by(Payment.invoice_id).subquery()
    return select(Invoice.id, Invoice.currency, Invoice.issue_date, Invoice.due_date, Invoice.total,
        func.coalesce(paid.c.paid, Decimal("0.00")).label("paid"),
        (Invoice.total - func.coalesce(paid.c.paid, Decimal("0.00"))).label("outstanding")).outerjoin(paid, paid.c.invoice_id == Invoice.id).where(Invoice.state == "issued").subquery()


def finance_totals(db, start, end, today):
    balances = invoice_balances()
    return table(db, select(balances.c.currency,
        func.coalesce(func.sum(balances.c.total).filter(balances.c.issue_date.between(start, end)), Decimal("0.00")).label("invoiced_in_period"),
        func.sum(balances.c.outstanding).label("outstanding_now"),
        func.coalesce(func.sum(balances.c.outstanding).filter(balances.c.due_date < today), Decimal("0.00")).label("overdue_now"),
        count_if(and_(balances.c.due_date < today, balances.c.outstanding > 0)).label("overdue_invoices")
    ).group_by(balances.c.currency).order_by(balances.c.currency))


def employee_scope(model, user, permissions, manage_permission):
    return [] if manage_permission in permissions else [model.employee_id.in_(select(Employee.id).where(Employee.user_id == user.id))]


def report(db, user, permissions, module, start, end, *, today=None):
    if module not in REPORT_PERMISSIONS:
        raise HTTPException(422, "Unknown report module")
    if "reports.view" not in permissions or REPORT_PERMISSIONS[module] not in permissions:
        raise HTTPException(403, "This report is not available with your permissions")
    beginning, ending = utc_bounds(start, end, 366)
    today = today or business_today()
    now = datetime.now(timezone.utc)
    output = {"module": module, "start": start, "end": end, "as_of": now, "timezone": settings.business_timezone, "metrics": {}, "tables": {}}
    values, tables = output["metrics"], output["tables"]
    if module == "tasks":
        values.update(metrics(db, Task, {"open_now": count_if(Task.status != "done"), "overdue_now": count_if(and_(Task.status != "done", Task.deadline < now)),
            "completed_now": count_if(Task.status == "done"), "created_in_period": count_if(and_(Task.created_at >= beginning, Task.created_at < ending))}))
        tables["status"] = distribution(db, Task, Task.status)
        tables["priority"] = distribution(db, Task, Task.priority)
        tables["open_workload"] = table(db, select(Task.assigned_to.label("user_id"), func.coalesce(User.name, "Unassigned").label("name"), func.count().label("open"))
            .outerjoin(User, User.id == Task.assigned_to).where(Task.status != "done").group_by(Task.assigned_to, User.name).order_by(func.count().desc(), Task.assigned_to))
        event_day = cast(func.timezone(settings.business_timezone, ActivityLog.created_at), Date)
        completion = or_(and_(ActivityLog.action == "updated", ActivityLog.details["changed"]["status"].as_string() == "done"),
            and_(ActivityLog.action == "created", ActivityLog.details["status"].as_string() == "done"))
        tables["completion_trend"] = table(db, select(event_day.label("date"), func.count(func.distinct(ActivityLog.entity_id)).label("completed"))
            .where(ActivityLog.entity_type == "task", completion, ActivityLog.created_at >= beginning, ActivityLog.created_at < ending)
            .group_by(event_day).order_by(event_day), 366)
        output["note"] = "Current task totals; completion trend counts recorded completion events per task per business day. V1 completions before activity logging have no trend history."
    elif module == "support":
        opened = and_(SupportTicket.created_at >= beginning, SupportTicket.created_at < ending)
        resolved = and_(SupportTicket.resolved_at >= beginning, SupportTicket.resolved_at < ending)
        values.update(metrics(db, SupportTicket, {"total_now": func.count(), "resolved_now": count_if(SupportTicket.status.in_(["resolved", "closed"])), "opened_in_period": count_if(opened), "resolved_in_period": count_if(resolved),
            "open_now": count_if(SupportTicket.status.not_in(["resolved", "closed"])),
            "response_samples": count_if(and_(opened, SupportTicket.first_response_at.is_not(None))),
            "average_response_seconds": func.avg(func.extract("epoch", SupportTicket.first_response_at - SupportTicket.created_at)).filter(opened),
            "resolution_samples": count_if(resolved),
            "average_resolution_seconds": func.avg(func.extract("epoch", SupportTicket.resolved_at - SupportTicket.created_at)).filter(resolved)}))
        tables["status"] = distribution(db, SupportTicket, SupportTicket.status, opened)
        for key, column, target, label in [("by_client", SupportTicket.client_id, Client, Client.name), ("by_category", SupportTicket.category_id, SupportCategory, SupportCategory.name), ("by_assignee", SupportTicket.assigned_to, User, User.name)]:
            if key == "by_client" and "clients.view" not in permissions:
                label = literal("Client #") + cast(column, String)
            tables[key] = table(db, select(column.label("id"), func.coalesce(label, "Unassigned").label("name"), func.count().label("tickets"))
                .select_from(SupportTicket).outerjoin(target, target.id == column).where(opened).group_by(column, label).order_by(func.count().desc(), column))
        output["note"] = "Breakdowns and response time use tickets opened in the period; resolution time uses tickets resolved in the period. Durations are elapsed seconds, excluding records without the corresponding timestamp."
    elif module == "clients":
        values.update(metrics(db, Client, {"active_now": count_if(Client.status == "active"), "inactive_now": count_if(Client.status == "inactive"), "archived_now": count_if(Client.status == "archived"),
            "new_in_period": count_if(and_(Client.created_at >= beginning, Client.created_at < ending))}))
        tables["product_adoption"] = table(db, select(Product.id, Product.name, func.count(func.distinct(ClientInstallation.client_id)).label("clients"), func.count().label("installations"))
            .select_from(ClientInstallation).join(Product).join(Client).where(ClientInstallation.status == "active", Client.status != "archived")
            .group_by(Product.id, Product.name).order_by(func.count().desc(), Product.id))
    elif module == "crm":
        values.update(metrics(db, Lead, {"leads_now": func.count(), "won_now": count_if(Lead.stage == "won"), "lost_now": count_if(Lead.stage == "lost"),
            "converted_now": count_if(Lead.converted_client_id.is_not(None)), "new_in_period": count_if(and_(Lead.created_at >= beginning, Lead.created_at < ending)),
            "lead_followups_due_now": count_if(and_(Lead.next_follow_up <= now, Lead.stage.not_in(["won", "lost"])))}))
        values.update(metrics(db, FollowUp, {"followups_due_now": count_if(and_(FollowUp.due_at <= now, FollowUp.status == "pending")),
            "followups_in_period": count_if(and_(FollowUp.due_at >= beginning, FollowUp.due_at < ending, FollowUp.status == "pending"))}))
        values["conversion_percent"] = (Decimal(values["converted_now"]) * 100 / Decimal(values["leads_now"])).quantize(Decimal("0.01")) if values["leads_now"] else Decimal("0.00")
        for key, model in [("lead_pipeline", Lead), ("opportunity_pipeline", Opportunity)]:
            tables[key] = table(db, select(model.stage, func.count().label("count"), func.sum(model.expected_value).label("expected_value"))
                .group_by(model.stage).order_by(model.stage))
        output["note"] = "Lead and opportunity estimates are separate pipelines, not additive revenue. Existing CRM estimates use the company currency convention (INR); conversion means a linked client, divided by all leads."
    elif module == "subscriptions":
        status = subscription_status_expression(today)
        values.update(metrics(db, Subscription, {"active_now": count_if(and_(Subscription.status == "active", Subscription.start_date <= today, Subscription.expiry_date >= today)),
            "trial_now": count_if(and_(Subscription.status == "trial", Subscription.start_date <= today, Subscription.expiry_date >= today)),
            "expiring_now": count_if(and_(Subscription.status.in_(["active", "trial"]), Subscription.start_date <= today, Subscription.expiry_date.between(today, today + timedelta(days=30)))),
            "expired_now": count_if(status == "expired")}))
        tables["status"] = distribution(db, Subscription, status)
        tables["renewal_value"] = table(db, select(Subscription.currency, func.count().label("subscriptions"), func.sum(Subscription.final_amount).label("renewal_value"))
            .where(Subscription.status.in_(["active", "trial"]), Subscription.start_date <= today, Subscription.expiry_date.between(today, today + timedelta(days=30)))
            .group_by(Subscription.currency).order_by(Subscription.currency))
        output["note"] = "Current status and the next 30 days of renewal value, using stored subscription prices. Expiry excludes grace; grace is an operational allowance."
    elif module == "finance":
        tables["invoices"] = finance_totals(db, start, end, today)
        tables["payments"] = table(db, select(Invoice.currency, func.sum(Payment.amount).label("paid_in_period"), func.count().label("payments"))
            .select_from(Payment).join(Invoice).where(posted_payment(), Payment.date.between(start, end)).group_by(Invoice.currency).order_by(Invoice.currency))
        output["note"] = "Issued invoices only. Period amounts use issue/payment dates; balances are current. Reversed payments are excluded, including reversals recorded after the selected period. Currencies are never added together."
    elif module == "expenses":
        tables["expenses"] = table(db, select(Expense.currency, func.sum(Expense.amount).label("expenses_in_period"), func.count().label("expenses"))
            .where(Expense.status == "recorded", Expense.date.between(start, end)).group_by(Expense.currency).order_by(Expense.currency))
    elif module == "attendance":
        scope = employee_scope(Attendance, user, permissions, "attendance.manage")
        conditions = [Attendance.date.between(start, end), *scope]
        duration = func.coalesce(func.sum(func.extract("epoch", Attendance.check_out - Attendance.check_in)), Decimal("0"))
        values.update(metrics(db, Attendance, {"recorded_days": func.count(), "present_days": count_if(Attendance.status == "present"), "late_days": count_if(Attendance.status == "late"),
            "recorded_absent_days": count_if(Attendance.status == "absent"), "open_sessions": count_if(and_(Attendance.check_in.is_not(None), Attendance.check_out.is_(None))), "worked_seconds": duration}, *conditions))
        tables["daily"] = table(db, select(Attendance.date, func.count().label("recorded_days"), duration.label("worked_seconds"))
            .where(*conditions).group_by(Attendance.date).order_by(Attendance.date), 366)
        output["scope"] = "team" if "attendance.manage" in permissions else "self"
        output["note"] = "Recorded attendance only, without inferring absence on unrecorded days. Working duration includes closed sessions only."
    elif module == "leave":
        scope = employee_scope(LeaveRequest, user, permissions, "leave.manage")
        conditions = [LeaveRequest.start_date <= end, LeaveRequest.end_date >= start, *scope]
        days = func.least(LeaveRequest.end_date, end) - func.greatest(LeaveRequest.start_date, start) + 1
        values.update(metrics(db, LeaveRequest, {"requests": func.count(), "approved_days": func.coalesce(func.sum(days).filter(LeaveRequest.status == "approved"), 0)}, *conditions))
        tables["status"] = distribution(db, LeaveRequest, LeaveRequest.status, *conditions)
        tables["usage_by_type"] = table(db, select(LeaveType.name, func.sum(days).label("approved_days")).select_from(LeaveRequest).join(LeaveType)
            .where(*conditions, LeaveRequest.status == "approved").group_by(LeaveType.id, LeaveType.name).order_by(LeaveType.name))
        output["scope"] = "team" if "leave.manage" in permissions else "self"
        output["note"] = "Inclusive calendar days clipped to the selected range; weekends are included. Cancelled/rejected requests do not count as approved leave usage."
    return encoded(output)


def csv_cell(value):
    # Prefix potentially executable spreadsheet cells, including whitespace/control prefixes.
    text = "" if value is None else str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")) else text


def report_csv(data):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["section", "row", "field", "value"])
    for key in ("module", "start", "end", "as_of", "timezone", "scope", "note"):
        if key in data:
            writer.writerow(["report", "", key, csv_cell(data[key])])
    for key, value in data["metrics"].items():
        writer.writerow(["metrics", "", csv_cell(key), csv_cell(value)])
    for name, group in data["tables"].items():
        writer.writerow([csv_cell(name), "", "truncated", str(group["truncated"]).lower()])
        for index, row in enumerate(group["rows"], 1):
            for key, value in row.items():
                writer.writerow([csv_cell(name), index, csv_cell(key), csv_cell(value)])
    return "\ufeff" + output.getvalue()
