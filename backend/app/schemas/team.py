from datetime import date, datetime
from typing import Literal
from pydantic import AwareDatetime, EmailStr, Field, field_validator, model_validator
from app.schemas.customers import InputModel


class EmployeeInput(InputModel):
    user_id: int | None = Field(None, gt=0)
    name: str = Field(min_length=1, max_length=200)
    department: str | None = Field(None, max_length=120)
    designation: str | None = Field(None, max_length=120)
    manager_id: int | None = Field(None, gt=0)
    phone: str | None = Field(None, max_length=40)
    email: EmailStr | None = None
    joining_date: date
    end_date: date | None = None
    status: Literal["active", "probation", "inactive", "terminated"] = "active"
    skills: list[str] = Field(default_factory=list, max_length=30)
    notes: str | None = Field(None, max_length=10000)

    @field_validator("skills")
    @classmethod
    def skills_valid(cls, value):
        result = sorted({item.strip() for item in value if item.strip()})
        if any(len(item) > 80 for item in result):
            raise ValueError("Skills must fit 80 characters each")
        return result

    @model_validator(mode="after")
    def dates_valid(self):
        if self.end_date and self.end_date < self.joining_date:
            raise ValueError("End date must be on or after joining date")
        if self.status in {"inactive", "terminated"} and not self.end_date:
            raise ValueError("An inactive or terminated profile requires an end date")
        return self


class EmployeeOut(EmployeeInput):
    id: int
    code: str
    created_at: datetime
    updated_at: datetime


class AttendancePolicy(InputModel):
    work_start: str = Field("09:00", pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    grace_minutes: int = Field(15, ge=0, le=180)
    late_enabled: bool = False
    work_days: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4], min_length=1, max_length=7)

    @field_validator("work_days")
    @classmethod
    def days_valid(cls, value):
        if any(day < 0 or day > 6 for day in value) or len(set(value)) != len(value):
            raise ValueError("Work days must be unique values from Monday=0 to Sunday=6")
        return sorted(value)


class EmployeeTarget(InputModel):
    employee_id: int | None = Field(None, gt=0)


class AttendanceOut(InputModel):
    id: int
    employee_id: int
    date: date
    check_in: datetime | None
    check_out: datetime | None
    timezone: str
    status: str
    working_seconds: int
    created_at: datetime
    updated_at: datetime


class CorrectionInput(EmployeeTarget):
    date: date
    check_in: AwareDatetime | None = None
    check_out: AwareDatetime | None = None
    attendance_status: Literal["present", "late", "absent"] = "present"
    reason: str = Field(min_length=5, max_length=5000)

    @model_validator(mode="after")
    def times_valid(self):
        if self.attendance_status == "absent":
            if self.check_in or self.check_out:
                raise ValueError("Absent entries cannot include check-in/out times")
        elif self.check_in is None:
            raise ValueError("Check-in is required for present/late entries")
        if self.check_out and (not self.check_in or self.check_out <= self.check_in):
            raise ValueError("Check-out must follow check-in")
        return self


class ReviewInput(InputModel):
    status: Literal["approved", "rejected"]
    note: str = Field(min_length=3, max_length=5000)


class CorrectionOut(InputModel):
    id: int
    employee_id: int
    date: date
    check_in: datetime | None
    check_out: datetime | None
    attendance_status: str
    reason: str
    status: str
    requested_by: int
    reviewed_by: int | None
    review_note: str | None
    reviewed_at: datetime | None
    before: dict | None
    created_at: datetime
    updated_at: datetime


class LeaveTypeInput(InputModel):
    name: str = Field(min_length=1, max_length=100)
    is_paid: bool = True
    is_active: bool = True


class LeaveTypeOut(LeaveTypeInput):
    id: int


class LeaveInput(EmployeeTarget):
    leave_type_id: int = Field(gt=0)
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=5000)

    @model_validator(mode="after")
    def dates_valid(self):
        if self.end_date < self.start_date or (self.end_date - self.start_date).days > 365:
            raise ValueError("Leave must cover 1–366 consecutive calendar days")
        return self


class LeaveOut(InputModel):
    id: int
    employee_id: int
    leave_type_id: int
    start_date: date
    end_date: date
    reason: str
    status: str
    requested_by: int
    reviewed_by: int | None
    review_note: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime
