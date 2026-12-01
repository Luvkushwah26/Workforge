"""Company-day attendance and approval workflows serialized per employee."""
import calendar
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import func, or_, select, text

from app.auth.permissions import ensure_permission
from app.config import settings
from app.models.platform import ApplicationSetting
from app.models.team import Attendance, AttendanceCorrection, Employee, LeaveRequest, LeaveType, employee_number
from app.models.user import User
from app.schemas.team import AttendanceOut, AttendancePolicy, EmployeeOut
from app.services.customers import get_record
from app.services.events import activity, audit, notify
from app.services.finance import finance_recipients
from app.utils.business_time import business_today


def utc_now():
    return datetime.now(timezone.utc)


def policy(db):
    row = db.get(ApplicationSetting, "attendance.policy")
    return AttendancePolicy.model_validate(row.value) if row else AttendancePolicy()


def my_employee(db, user):
    return db.scalar(select(Employee).where(Employee.user_id == user.id))


def employee_access(db, user, employee_id, manage_permission, *, lock=False):
    if employee_id is None:
        row = my_employee(db, user)
        if row is None:
            raise HTTPException(404, "Ask an administrator to link your employee profile")
        employee_id = row.id
    row = get_record(db, Employee, employee_id, lock=lock)
    if row.user_id != user.id:
        ensure_permission(db, user, manage_permission)
    return row


def employee_active(row, day=None):
    day = day or business_today(utc_now())
    if row.status not in {"active", "probation"} or row.joining_date > day or (row.end_date and row.end_date < day):
        raise HTTPException(409, "Employee is not active on this date")


def employee_out(row, permissions, user_id=None):
    data = {key: getattr(row, key) for key in EmployeeOut.model_fields}
    if "employees.manage" not in permissions:
        data["notes"] = None
        if row.user_id != user_id:
            data["phone"], data["email"] = None, None
    return data


def save_employee(db, user, payload, employee_id=None):
    # Serializing hierarchy edits prevents concurrent manager cycles.
    db.execute(text("SELECT pg_advisory_xact_lock(782701)"))
    row = get_record(db, Employee, employee_id, lock=True) if employee_id else None
    if payload.user_id:
        account = get_record(db, User, payload.user_id)
        if not account.is_active:
            raise HTTPException(422, "Choose an active login account")
        duplicate = db.scalar(select(Employee.id).where(Employee.user_id == payload.user_id, Employee.id != employee_id))
        if duplicate:
            raise HTTPException(409, "This login already has an employee profile")
    if row and row.user_id is not None and row.user_id != payload.user_id:
        raise HTTPException(409, "A linked login cannot be reassigned; retain the profile and its history")
    seen = {employee_id} if employee_id else set()
    manager = payload.manager_id
    while manager:
        if manager in seen:
            raise HTTPException(422, "Employee manager relationships cannot form a cycle")
        seen.add(manager)
        manager_row = get_record(db, Employee, manager)
        manager = manager_row.manager_id
    if row:
        if payload.status in {"inactive", "terminated"} and db.scalar(select(Attendance.id).where(Attendance.employee_id == row.id, Attendance.check_in.is_not(None), Attendance.check_out.is_(None))):
            raise HTTPException(409, "Close or correct the open attendance session before ending employment")
        earliest = db.scalar(select(func.min(Attendance.date)).where(Attendance.employee_id == row.id))
        latest = db.scalar(select(func.max(Attendance.date)).where(Attendance.employee_id == row.id))
        if (earliest and payload.joining_date > earliest) or (latest and payload.end_date and payload.end_date < latest):
            raise HTTPException(409, "Employment dates must preserve existing attendance history")
    before = jsonable_encoder({key: getattr(row, key) for key in type(payload).model_fields}) if row else None
    if row is None:
        row = Employee(code=f"EMP-{db.scalar(employee_number.next_value()):04d}", created_by=user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    activity(db, user, "employee", row.id, "updated" if before else "created", code=row.code, status=row.status)
    audit(db, user, "employee.saved", "employee", row.id, before=before, after=payload.model_dump(mode="json"))
    return row


def attendance_out(row, now=None):
    now = now or utc_now()
    seconds = max(0, int(((row.check_out or now) - row.check_in).total_seconds())) if row.check_in else 0
    return {**{key: getattr(row, key) for key in AttendanceOut.model_fields if key != "working_seconds"}, "working_seconds": seconds}


def clock_in(db, user, employee):
    now = utc_now()
    zone = ZoneInfo(settings.business_timezone)
    local = now.astimezone(zone)
    employee_active(employee, local.date())
    if db.scalar(select(Attendance.id).where(Attendance.employee_id == employee.id, or_(Attendance.date == local.date(), (Attendance.check_in.is_not(None) & Attendance.check_out.is_(None))))):
        raise HTTPException(409, "Attendance already exists today or a previous session is still open")
    rules = policy(db)
    start = datetime.combine(local.date(), time.fromisoformat(rules.work_start), zone) + timedelta(minutes=rules.grace_minutes)
    status = "late" if rules.late_enabled and local.weekday() in rules.work_days and local > start else "present"
    row = Attendance(employee_id=employee.id, date=local.date(), check_in=now, timezone=settings.business_timezone, status=status)
    db.add(row)
    db.flush()
    activity(db, user, "attendance", row.id, "checked_in", employee_id=employee.id, date=str(row.date))
    return row


def clock_out(db, user, employee):
    row = db.scalar(select(Attendance).where(Attendance.employee_id == employee.id, Attendance.check_in.is_not(None), Attendance.check_out.is_(None)).with_for_update())
    if row is None:
        raise HTTPException(409, "No open attendance session")
    now = utc_now()
    if now <= row.check_in or now - row.check_in > timedelta(hours=36):
        raise HTTPException(409, "Invalid session duration; request an attendance correction")
    row.check_out = now
    activity(db, user, "attendance", row.id, "checked_out", employee_id=employee.id)
    return row


def validate_correction_time(payload, employee, zone_name):
    now = utc_now()
    if payload.date > business_today(now) or payload.date < employee.joining_date or (employee.end_date and payload.date > employee.end_date):
        raise HTTPException(422, "Correction date must be within employment and not in the future")
    if payload.check_in:
        if payload.check_in.astimezone(ZoneInfo(zone_name)).date() != payload.date:
            raise HTTPException(422, "Check-in must fall on the attendance date in the business timezone")
        if payload.check_in > now or (payload.check_out and payload.check_out > now):
            raise HTTPException(422, "Attendance times cannot be in the future")
        if payload.check_out and payload.check_out - payload.check_in > timedelta(hours=36):
            raise HTTPException(422, "Attendance sessions cannot exceed 36 hours")


def request_correction(db, user, employee, payload):
    existing = db.scalar(select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date == payload.date))
    validate_correction_time(payload, employee, existing.timezone if existing else settings.business_timezone)
    if db.scalar(select(AttendanceCorrection.id).where(AttendanceCorrection.employee_id == employee.id, AttendanceCorrection.date == payload.date, AttendanceCorrection.status == "pending")):
        raise HTTPException(409, "A correction is already pending for this employee/date")
    row = AttendanceCorrection(**payload.model_dump(exclude={"employee_id"}), employee_id=employee.id, requested_by=user.id)
    db.add(row)
    db.flush()
    activity(db, user, "attendance_correction", row.id, "requested", employee_id=employee.id, date=str(row.date))
    for reviewer in finance_recipients(db, "attendance.manage"):
        if reviewer != user.id:
            notify(db, reviewer, "attendance.correction_requested", "Attendance correction requested", f"Review correction #{row.id}.", "attendance_correction", row.id, f"attendance-correction:{row.id}:requested")
    return row


def review_correction(db, user, row, employee, payload):
    if row.requested_by == user.id or employee.user_id == user.id:
        raise HTTPException(403, "Another attendance manager must review your own correction")
    if row.status != "pending":
        if row.status == payload.status and row.review_note == payload.note:
            return row
        raise HTTPException(409, "This correction has already been reviewed")
    if payload.status == "approved":
        target = db.scalar(select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date == row.date).with_for_update())
        validate_correction_time(row, employee, target.timezone if target else settings.business_timezone)
        if row.check_in:
            others = select(Attendance.id).where(Attendance.employee_id == employee.id, Attendance.date != row.date,
                Attendance.check_in.is_not(None), or_(Attendance.check_out.is_(None), Attendance.check_out > row.check_in))
            if row.check_out:
                others = others.where(Attendance.check_in < row.check_out)
            if db.scalar(others):
                raise HTTPException(409, "Correction overlaps another attendance session")
        row.before = jsonable_encoder(attendance_out(target)) if target else None
        if target is None:
            target = Attendance(employee_id=employee.id, date=row.date, timezone=settings.business_timezone)
            db.add(target)
        target.check_in, target.check_out, target.status = row.check_in, row.check_out, row.attendance_status
        db.flush()
        activity(db, user, "attendance", target.id, "corrected", employee_id=employee.id, correction_id=row.id)
    row.status, row.reviewed_by, row.review_note, row.reviewed_at = payload.status, user.id, payload.note, utc_now()
    activity(db, user, "attendance_correction", row.id, payload.status, employee_id=employee.id)
    audit(db, user, f"attendance.correction.{payload.status}", "attendance_correction", row.id, before=row.before, proposed={"check_in": row.check_in, "check_out": row.check_out, "status": row.attendance_status}, note=payload.note)
    notify(db, employee.user_id, f"attendance.correction_{payload.status}", f"Attendance correction {payload.status}", f"Correction for {row.date} was {payload.status}.", "attendance_correction", row.id, f"attendance-correction:{row.id}:{payload.status}")
    return row


def overlaps_leave(db, employee_id, start, end, exclude=None):
    return db.scalar(select(LeaveRequest.id).where(LeaveRequest.employee_id == employee_id, LeaveRequest.id != exclude,
        LeaveRequest.status.in_(["pending", "approved"]), LeaveRequest.start_date <= end, LeaveRequest.end_date >= start))


def request_leave(db, user, employee, payload):
    employee_active(employee)
    if payload.start_date < employee.joining_date or (employee.end_date and payload.end_date > employee.end_date):
        raise HTTPException(422, "Leave must fall within the employee's employment dates")
    if not get_record(db, LeaveType, payload.leave_type_id).is_active:
        raise HTTPException(422, "Choose an active leave type")
    if overlaps_leave(db, employee.id, payload.start_date, payload.end_date):
        raise HTTPException(409, "Leave overlaps a pending or approved request")
    row = LeaveRequest(**payload.model_dump(exclude={"employee_id"}), employee_id=employee.id, requested_by=user.id)
    db.add(row)
    db.flush()
    activity(db, user, "leave_request", row.id, "requested", employee_id=employee.id, start_date=str(row.start_date), end_date=str(row.end_date))
    for reviewer in finance_recipients(db, "leave.manage"):
        if reviewer != user.id:
            notify(db, reviewer, "leave.requested", "Leave approval requested", f"Review leave request #{row.id}.", "leave_request", row.id, f"leave:{row.id}:requested")
    return row


def review_leave(db, user, employee, row, payload):
    if row.requested_by == user.id or employee.user_id == user.id:
        raise HTTPException(403, "Another leave manager must review your own request")
    if row.status != "pending":
        if row.status == payload.status and row.review_note == payload.note:
            return row
        raise HTTPException(409, "This leave request has already been reviewed")
    if payload.status == "approved":
        employee_active(employee)
        if row.start_date < employee.joining_date or (employee.end_date and row.end_date > employee.end_date):
            raise HTTPException(409, "Leave no longer falls within employment dates; reject the request")
        if overlaps_leave(db, employee.id, row.start_date, row.end_date, row.id):
            raise HTTPException(409, "Leave overlaps another request")
    row.status, row.reviewed_by, row.review_note, row.reviewed_at = payload.status, user.id, payload.note, utc_now()
    activity(db, user, "leave_request", row.id, payload.status, employee_id=employee.id)
    audit(db, user, f"leave.{payload.status}", "leave_request", row.id, note=payload.note)
    notify(db, employee.user_id, f"leave.{payload.status}", f"Leave {payload.status}", f"Your leave from {row.start_date} to {row.end_date} was {payload.status}.", "leave_request", row.id, f"leave:{row.id}:{payload.status}")
    return row


def month_bounds(month):
    year, number = map(int, month.split("-"))
    if not 1 <= year <= 9998 or not 1 <= number <= 12:
        raise HTTPException(422, "Invalid calendar month")
    return date(year, number, 1), date(year, number, calendar.monthrange(year, number)[1])


def monthly_summary(db, employee, month):
    start, end = month_bounds(month)
    today = business_today(utc_now())
    rules = policy(db)
    rows = db.scalars(select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date.between(start, end))).all()
    records = {row.date: attendance_out(row) for row in rows}
    leaves = db.scalars(select(LeaveRequest).where(LeaveRequest.employee_id == employee.id, LeaveRequest.status == "approved", LeaveRequest.start_date <= end, LeaveRequest.end_date >= start)).all()
    days, counts = [], {"present": 0, "late": 0, "absent": 0, "leave": 0}
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        entry = records.get(day)
        leave = next((row for row in leaves if row.start_date <= day <= row.end_date), None)
        status = entry["status"] if entry else "not_employed" if day < employee.joining_date or (employee.end_date and day > employee.end_date) else "off_day" if day.weekday() not in rules.work_days else "leave" if leave else "absent" if day < today else "not_checked_in" if day == today else "scheduled"
        if status in counts:
            counts[status] += 1
        days.append({"date": day, "status": status, "attendance": entry, "leave_id": leave.id if leave else None})
    return {"employee_id": employee.id, "employee_name": employee.name, "month": month, "timezone": settings.business_timezone,
        "counts": counts, "working_seconds": sum(entry["working_seconds"] for entry in records.values()), "days": days}
