from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.auth.dependencies import get_current_user, require_roles
from app.auth.security import hash_password
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.auth.permissions import require_permission
from app.services.events import audit

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=List[UserOut])
def list_users(response: Response, search: str = Query("", max_length=100), offset: int = Query(0, ge=0), limit: int | None = Query(None, ge=1, le=100), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Everyone can see the team directory (needed to assign/filter tasks by user).
    query = db.query(User).filter(User.name.ilike(f"%{search}%"))
    response.headers["X-Total-Count"] = str(query.count())
    query = query.order_by(User.name, User.id).offset(offset)
    return query.limit(limit).all() if limit is not None else query.all()


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("settings.manage"))])
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.admin)),
):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        name=payload.name,
        username=payload.username,
        email=payload.email,
        role=payload.role,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.flush()
        audit(db, _admin, "user.created", "user", user.id, role=user.role.value)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username or email already registered") from None
    db.refresh(user)
    return user


@router.patch("/me", response_model=UserOut)
def update_my_profile(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Members can edit their own basic info, but not their own role.
    data = payload.model_dump(exclude_unset=True, exclude={"role", "is_active"})
    for field, value in data.items():
        setattr(current_user, field, value)
    audit(db, current_user, "profile.updated", "user", current_user.id, fields=sorted(data))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered") from None
    db.refresh(current_user)
    return current_user


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}", response_model=UserOut, dependencies=[Depends(require_permission("settings.manage"))])
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.admin)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == _admin.id and (payload.is_active == 0 or (payload.role is not None and payload.role != UserRole.admin)):
        raise HTTPException(409, "Another administrator must deactivate or demote your account")
    before_role = user.role.value
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    audit(db, _admin, "user.updated", "user", user.id, fields=sorted(payload.model_fields_set), before_role=before_role, after_role=user.role.value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered") from None
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_permission("settings.manage"))])
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.admin)),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    audit(db, admin, "user.deleted", "user", user.id)
    db.delete(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This account has linked records or retained history and cannot be deleted") from None
