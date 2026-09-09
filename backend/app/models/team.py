"""Optional HR profiles and internal attendance, independent of authentication."""
from sqlalchemy import Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, Index, Integer, JSON, Sequence, String, Text, UniqueConstraint, text
from app.database import Base
from app.models.customers import Timestamps

employee_number = Sequence("employee_number_seq", metadata=Base.metadata)


class Employee(Timestamps, Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), nullable=False, unique=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    name = Column(String(200), nullable=False, index=True)
    department = Column(String(120), index=True)
    designation = Column(String(120))
    manager_id = Column(Integer, ForeignKey("employees.id"), index=True)
    phone = Column(String(40))
    email = Column(String(254))
    joining_date = Column(Date, nullable=False)
    end_date = Column(Date)
    status = Column(String(20), nullable=False, default="active", index=True)
    skills = Column(JSON, nullable=False, default=list)
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','probation','inactive','terminated')", name="ck_employee_status"),
        CheckConstraint("end_date IS NULL OR end_date >= joining_date", name="ck_employee_dates"),
        CheckConstraint("manager_id IS NULL OR manager_id != id", name="ck_employee_manager"),
    )


class Attendance(Timestamps, Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    check_in = Column(DateTime(timezone=True))
    check_out = Column(DateTime(timezone=True))
    timezone = Column(String(64), nullable=False)
    status = Column(String(20), nullable=False)
    __table_args__ = (
        UniqueConstraint("employee_id", "date", name="uq_attendance_employee_date"),
        Index("uq_attendance_open_employee", "employee_id", unique=True, postgresql_where=text("check_in IS NOT NULL AND check_out IS NULL")),
        CheckConstraint("(status = 'absent' AND check_in IS NULL AND check_out IS NULL) OR (status IN ('present','late') AND check_in IS NOT NULL)", name="ck_attendance_state"),
        CheckConstraint("check_out IS NULL OR check_out > check_in", name="ck_attendance_order"),
    )


class AttendanceCorrection(Timestamps, Base):
    __tablename__ = "attendance_corrections"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    check_in = Column(DateTime(timezone=True))
    check_out = Column(DateTime(timezone=True))
    attendance_status = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="pending", index=True)
    requested_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    review_note = Column(Text)
    reviewed_at = Column(DateTime(timezone=True))
    before = Column(JSON)
    __table_args__ = (
        Index("uq_pending_attendance_correction", "employee_id", "date", unique=True, postgresql_where=text("status = 'pending'")),
        CheckConstraint("status IN ('pending','approved','rejected')", name="ck_attendance_correction_status"),
        CheckConstraint("attendance_status IN ('present','late','absent')", name="ck_correction_attendance_status"),
    )


class LeaveType(Timestamps, Base):
    __tablename__ = "leave_types"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    is_paid = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)


class LeaveRequest(Timestamps, Base):
    __tablename__ = "leave_requests"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    requested_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    review_note = Column(Text)
    reviewed_at = Column(DateTime(timezone=True))
    __table_args__ = (
        Index("ix_leave_status_dates", "status", "start_date", "end_date"),
        CheckConstraint("status IN ('pending','approved','rejected','cancelled')", name="ck_leave_status"),
        CheckConstraint("end_date >= start_date", name="ck_leave_dates"),
    )
