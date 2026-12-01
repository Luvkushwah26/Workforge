from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, require_roles
from app.database import get_db
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate
from app.services.documents import retain_deleted_project_documents
from app.auth.permissions import require_permission
from app.services.events import activity, audit
from sqlalchemy.exc import IntegrityError

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/", response_model=List[ProjectOut])
def list_projects(response: Response, search: str = Query("", max_length=200), project_id: int | None = None, offset: int = Query(0, ge=0), limit: int | None = Query(None, ge=1, le=100), db: Session = Depends(get_db), current_user: User = Depends(require_permission("projects.view"))):
    query = db.query(Project).filter(Project.name.ilike(f"%{search}%"))
    if isinstance(project_id, int):
        query = query.filter(Project.id == project_id)
    response.headers["X-Total-Count"] = str(query.count())
    query = query.order_by(Project.name, Project.id).offset(offset)
    if limit is not None:
        query = query.limit(limit)
    return query.all()


@router.post("/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("projects.create"))])
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.manager)),
):
    if db.query(Project).filter(Project.name == payload.name).first():
        raise HTTPException(status_code=400, detail="A project with this name already exists")

    project = Project(**payload.model_dump(), created_by=current_user.id)
    db.add(project)
    try:
        db.flush()
        activity(db, current_user, "project", project.id, "created", title=project.name)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Project name already exists") from None
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("projects.view"))
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectOut, dependencies=[Depends(require_permission("projects.edit"))])
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(UserRole.admin, UserRole.manager)),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    try:
        activity(db, _user, "project", project.id, "updated", title=project.name, fields=sorted(payload.model_fields_set))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Project name already exists") from None
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_permission("projects.delete"))])
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.admin)),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    retain_deleted_project_documents(db, project_id)
    activity(db, _admin, "project", project_id, "deleted", title=project.name)
    audit(db, _admin, "project.deleted", "project", project_id)
    db.delete(project)
    db.commit()
