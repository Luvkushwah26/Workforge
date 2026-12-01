from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.permissions import effective_permissions, require_permission
from app.database import get_db
from app.models.platform import ApplicationSetting
from app.models.team import Attendance, AttendanceCorrection, Employee, LeaveRequest, LeaveType
from app.models.user import User
from app.schemas.customers import Page
from app.schemas.team import AttendanceOut, AttendancePolicy, CorrectionInput, CorrectionOut, EmployeeInput, EmployeeOut, EmployeeTarget, LeaveInput, LeaveOut, LeaveTypeInput, LeaveTypeOut, ReviewInput
from app.services import team as service
from app.services.customers import get_record, page
from app.services.events import activity, audit, notify
from app.services.resources import unique_catalog_name
from app.utils.business_time import business_today

router = APIRouter(tags=["team"])


@router.get("/employees/me", response_model=EmployeeOut | None)
def mine(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = service.my_employee(db, user)
    return service.employee_out(row, effective_permissions(db, user), user.id) if row else None


@router.get("/employees", response_model=Page[EmployeeOut])
def employees(search: str = Query("", max_length=200), status: Literal["active", "probation", "inactive", "terminated"] | None = None, department: str | None = Query(None, max_length=120), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("employees.view"))):
    query = select(Employee).where(or_(Employee.name.ilike(f"%{search}%"), Employee.code.ilike(f"%{search}%")))
    if status:
        query = query.where(Employee.status == status)
    if department:
        query = query.where(Employee.department == department)
    result = page(db, query.order_by(Employee.name, Employee.id), offset, limit)
    permissions = effective_permissions(db, user)
    result["items"] = [service.employee_out(row, permissions, user.id) for row in result["items"]]
    return result


@router.post("/employees", response_model=EmployeeOut, status_code=201)
def add_employee(payload: EmployeeInput, db: Session = Depends(get_db), user: User = Depends(require_permission("employees.manage"))):
    row = service.save_employee(db, user, payload)
    db.commit()
    return service.employee_out(row, effective_permissions(db, user), user.id)


@router.get("/employees/{employee_id}", response_model=EmployeeOut)
def employee(employee_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("employees.view"))):
    return service.employee_out(get_record(db, Employee, employee_id), effective_permissions(db, user), user.id)


@router.put("/employees/{employee_id}", response_model=EmployeeOut)
def edit_employee(employee_id: int, payload: EmployeeInput, db: Session = Depends(get_db), user: User = Depends(require_permission("employees.manage"))):
    row = service.save_employee(db, user, payload, employee_id)
    db.commit()
    return service.employee_out(row, effective_permissions(db, user), user.id)


@router.get("/attendance/policy", response_model=AttendancePolicy)
def attendance_policy(db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    return service.policy(db)


@router.put("/attendance/policy", response_model=AttendancePolicy)
def update_policy(payload: AttendancePolicy, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.manage"))):
    row = db.get(ApplicationSetting, "attendance.policy")
    if row is None:
        row = ApplicationSetting(key="attendance.policy")
        db.add(row)
    row.value, row.updated_by = payload.model_dump(), user.id
    audit(db, user, "attendance.policy.updated", "setting", policy=row.value)
    db.commit()
    return payload


def scoped(db, user, model, permission, employee_id):
    query = select(model)
    if employee_id is not None or permission not in effective_permissions(db, user):
        employee = service.employee_access(db, user, employee_id, permission)
        query = query.where(model.employee_id == employee.id)
    return query


@router.get("/attendance", response_model=Page[AttendanceOut])
def attendance(month: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"), employee_id: int | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    start, end = service.month_bounds(month or business_today(service.utc_now()).strftime("%Y-%m"))
    query = scoped(db, user, Attendance, "attendance.manage", employee_id).where(Attendance.date.between(start, end))
    result = page(db, query.order_by(Attendance.date.desc(), Attendance.id.desc()), offset, limit)
    result["items"] = [service.attendance_out(row) for row in result["items"]]
    return result


@router.get("/attendance/summary")
def summary(month: str = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$"), employee_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    return service.monthly_summary(db, service.employee_access(db, user, employee_id, "attendance.manage"), month)


@router.get("/attendance/current")
def current_attendance(employee_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    employee = service.employee_access(db, user, employee_id, "attendance.manage")
    today = business_today(service.utc_now())
    rows = db.scalars(select(Attendance).where(Attendance.employee_id == employee.id, or_(Attendance.date == today, Attendance.check_in.is_not(None) & Attendance.check_out.is_(None)))).all()
    opened = next((row for row in rows if row.check_in and row.check_out is None), None)
    current = next((row for row in rows if row.date == today), None)
    eligible = employee.status in {"active", "probation"} and employee.joining_date <= today and (not employee.end_date or employee.end_date >= today)
    return {"employee_id": employee.id, "business_date": today, "timezone": service.settings.business_timezone,
        "open_session": service.attendance_out(opened) if opened else None, "today": service.attendance_out(current) if current else None,
        "can_check_in": bool(eligible and not opened and not current)}


@router.post("/attendance/check-in", response_model=AttendanceOut, status_code=201)
def check_in(payload: EmployeeTarget, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    employee = service.employee_access(db, user, payload.employee_id, "attendance.manage", lock=True)
    row = service.clock_in(db, user, employee)
    db.commit()
    return service.attendance_out(row)


@router.post("/attendance/check-out", response_model=AttendanceOut)
def check_out(payload: EmployeeTarget, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    employee = service.employee_access(db, user, payload.employee_id, "attendance.manage", lock=True)
    row = service.clock_out(db, user, employee)
    db.commit()
    return service.attendance_out(row)


@router.get("/attendance/corrections", response_model=Page[CorrectionOut])
def corrections(employee_id: int | None = None, status: Literal["pending", "approved", "rejected"] | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    query = scoped(db, user, AttendanceCorrection, "attendance.manage", employee_id)
    if status:
        query = query.where(AttendanceCorrection.status == status)
    return page(db, query.order_by(AttendanceCorrection.id.desc()), offset, limit)


@router.post("/attendance/corrections", response_model=CorrectionOut, status_code=201)
def correction(payload: CorrectionInput, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.view"))):
    employee = service.employee_access(db, user, payload.employee_id, "attendance.manage", lock=True)
    row = service.request_correction(db, user, employee, payload)
    db.commit()
    return row


@router.post("/attendance/corrections/{correction_id}/review", response_model=CorrectionOut)
def correction_review(correction_id: int, payload: ReviewInput, db: Session = Depends(get_db), user: User = Depends(require_permission("attendance.manage"))):
    initial = get_record(db, AttendanceCorrection, correction_id)
    employee = get_record(db, Employee, initial.employee_id, lock=True)
    row = get_record(db, AttendanceCorrection, correction_id, lock=True)
    service.review_correction(db, user, row, employee, payload)
    db.commit()
    return row


@router.get("/leave-types", response_model=Page[LeaveTypeOut])
def leave_types(search: str = Query("", max_length=100), active: bool | None = True, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("leave.view"))):
    query = select(LeaveType).where(LeaveType.name.ilike(f"%{search}%"))
    if active is not None:
        query = query.where(LeaveType.is_active == active)
    return page(db, query.order_by(LeaveType.name), offset, limit)


def save_leave_type(db, user, payload, row=None):
    unique_catalog_name(db, LeaveType, payload.name, row.id if row else None)
    if row is None:
        row = LeaveType()
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    audit(db, user, "leave_type.saved", "leave_type", row.id)
    db.commit()
    return row


@router.post("/leave-types", response_model=LeaveTypeOut, status_code=201)
def add_leave_type(payload: LeaveTypeInput, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.manage"))):
    return save_leave_type(db, user, payload)


@router.put("/leave-types/{type_id}", response_model=LeaveTypeOut)
def edit_leave_type(type_id: int, payload: LeaveTypeInput, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.manage"))):
    return save_leave_type(db, user, payload, get_record(db, LeaveType, type_id, lock=True))


@router.get("/leave-types/{type_id}", response_model=LeaveTypeOut)
def leave_type(type_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.view"))):
    return get_record(db, LeaveType, type_id)


@router.get("/leave-requests", response_model=Page[LeaveOut])
def leaves(employee_id: int | None = None, status: Literal["pending", "approved", "rejected", "cancelled"] | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("leave.view"))):
    query = scoped(db, user, LeaveRequest, "leave.manage", employee_id)
    if status:
        query = query.where(LeaveRequest.status == status)
    return page(db, query.order_by(LeaveRequest.id.desc()), offset, limit)


@router.get("/leave-requests/{leave_id}", response_model=LeaveOut)
def leave_detail(leave_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.view"))):
    row = get_record(db, LeaveRequest, leave_id)
    service.employee_access(db, user, row.employee_id, "leave.manage")
    return row


@router.post("/leave-requests", response_model=LeaveOut, status_code=201)
def add_leave(payload: LeaveInput, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.view"))):
    employee = service.employee_access(db, user, payload.employee_id, "leave.manage", lock=True)
    row = service.request_leave(db, user, employee, payload)
    db.commit()
    return row


@router.post("/leave-requests/{leave_id}/review", response_model=LeaveOut)
def leave_review(leave_id: int, payload: ReviewInput, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.manage"))):
    initial = get_record(db, LeaveRequest, leave_id)
    employee = get_record(db, Employee, initial.employee_id, lock=True)
    row = get_record(db, LeaveRequest, leave_id, lock=True)
    service.review_leave(db, user, employee, row, payload)
    db.commit()
    return row


@router.post("/leave-requests/{leave_id}/cancel", response_model=LeaveOut)
def cancel_leave(leave_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("leave.view"))):
    initial = get_record(db, LeaveRequest, leave_id)
    employee = service.employee_access(db, user, initial.employee_id, "leave.manage", lock=True)
    row = get_record(db, LeaveRequest, leave_id, lock=True)
    if row.status not in {"pending", "approved", "cancelled"}:
        raise HTTPException(409, "A rejected request cannot be cancelled")
    if row.status == "approved" and row.start_date <= business_today(service.utc_now()) and "leave.manage" not in effective_permissions(db, user):
        raise HTTPException(403, "A manager must cancel approved leave that has started")
    if row.status != "cancelled":
        row.status = "cancelled"
        activity(db, user, "leave_request", row.id, "cancelled", employee_id=employee.id)
        audit(db, user, "leave.cancelled", "leave_request", row.id)
        notify(db, employee.user_id, "leave.cancelled", "Leave cancelled", f"Leave request #{row.id} was cancelled.", "leave_request", row.id, f"leave:{row.id}:cancelled")
    db.commit()
    return row
