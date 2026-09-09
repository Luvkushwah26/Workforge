from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth.dependencies import get_current_user
from app.auth.permissions import effective_permissions
from app.database import get_db
from app.models.team import Employee
from app.models.user import User
from app.services.operations import calendar_events, global_search

router = APIRouter(tags=["shared operations"])


@router.get("/operations/context")
def context(user: User = Depends(get_current_user)):
    from app.config import settings
    from app.utils.business_time import business_today
    return {"timezone": settings.business_timezone, "business_date": business_today()}


@router.get("/search")
def search(q: str = Query(..., min_length=2, max_length=100), resource: str | None = None, offset: int = Query(0, ge=0, le=1000), limit: int = Query(5, ge=1, le=25), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return global_search(db, user, effective_permissions(db, user), q, resource, offset, limit)


@router.get("/calendar")
def calendar(start: date, end: date, kind: list[str] | None = Query(None), offset: int = Query(0, ge=0, le=10000), limit: int = Query(100, ge=1, le=200), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return calendar_events(db, user, effective_permissions(db, user), start, end, kind, offset, limit)


@router.get("/directory/users/{user_id}")
def directory_profile(user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.get(User, user_id)
    if not row or not row.is_active:
        raise HTTPException(404, "Directory user not found")
    employee_id = db.scalar(select(Employee.id).where(Employee.user_id == row.id)) if "employees.view" in effective_permissions(db, user) else None
    return {"id": row.id, "name": row.name, "employee_id": employee_id}
