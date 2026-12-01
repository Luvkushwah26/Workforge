from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.permissions import require_permission
from app.database import get_db
from app.models.customers import FollowUp, Lead, Opportunity
from app.models.user import User
from app.schemas.customers import ClientOut, FollowUpInput, FollowUpOut, FollowUpState, LeadInput, LeadOut, OpportunityInput, OpportunityOut, Page, Stage, StageInput
from app.services.customers import convert_lead, get_record, page, sales_event, update_record, validate_links
from app.services.events import activity, notify

router = APIRouter(prefix="/crm", tags=["crm"])


@router.get("/leads", response_model=Page[LeadOut])
def leads(search: str = Query("", max_length=200), stage: Stage | None = None, assigned_to: int | None = None,
          offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
          db: Session = Depends(get_db), user: User = Depends(require_permission("crm.view"))):
    query = select(Lead)
    if search:
        query = query.where(or_(Lead.name.ilike(f"%{search}%"), Lead.organization.ilike(f"%{search}%"), Lead.email.ilike(f"%{search}%")))
    if stage:
        query = query.where(Lead.stage == stage)
    if assigned_to:
        query = query.where(Lead.assigned_to == assigned_to)
    return page(db, query.order_by(Lead.updated_at.desc(), Lead.id.desc()), offset, limit)


@router.post("/leads", response_model=LeadOut, status_code=201)
def add_lead(payload: LeadInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.create"))):
    validate_links(db, payload.model_dump())
    row = Lead(**payload.model_dump(), created_by=user.id)
    db.add(row)
    db.flush()
    sales_event(db, user, row, "lead", "created")
    db.commit()
    return row


@router.get("/leads/{lead_id}", response_model=LeadOut)
def lead_detail(lead_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.view"))):
    return get_record(db, Lead, lead_id)


@router.put("/leads/{lead_id}", response_model=LeadOut)
def edit_lead(lead_id: int, payload: LeadInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = get_record(db, Lead, lead_id, lock=True)
    if row.converted_client_id and payload.stage != "won":
        raise HTTPException(409, "A converted lead must remain won")
    previous = row.assigned_to
    update_record(db, user, row, payload.model_dump(), "lead")
    if previous != row.assigned_to:
        sales_event(db, user, row, "lead", "assigned", previous)
    db.commit()
    return row


@router.patch("/leads/{lead_id}/stage", response_model=LeadOut)
def lead_stage(lead_id: int, payload: StageInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = get_record(db, Lead, lead_id, lock=True)
    if row.converted_client_id and payload.stage != "won":
        raise HTTPException(409, "A converted lead must remain won")
    update_record(db, user, row, payload.model_dump(), "lead")
    db.commit()
    return row


@router.post("/leads/{lead_id}/convert", response_model=ClientOut)
def lead_conversion(lead_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = convert_lead(db, user, lead_id)
    db.commit()
    return row


@router.get("/opportunities", response_model=Page[OpportunityOut])
def opportunities(search: str = Query("", max_length=200), stage: Stage | None = None, lead_id: int | None = None, client_id: int | None = None, assigned_to: int | None = None,
                  offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("crm.view"))):
    query = select(Opportunity).where(Opportunity.title.ilike(f"%{search}%"))
    for field, value in (("stage", stage), ("lead_id", lead_id), ("client_id", client_id), ("assigned_to", assigned_to)):
        if value is not None:
            query = query.where(getattr(Opportunity, field) == value)
    return page(db, query.order_by(Opportunity.updated_at.desc(), Opportunity.id.desc()), offset, limit)


@router.post("/opportunities", response_model=OpportunityOut, status_code=201)
def add_opportunity(payload: OpportunityInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.create"))):
    validate_links(db, payload.model_dump())
    row = Opportunity(**payload.model_dump(), created_by=user.id)
    db.add(row)
    db.flush()
    sales_event(db, user, row, "opportunity", "created")
    db.commit()
    return row


@router.get("/opportunities/{opportunity_id}", response_model=OpportunityOut)
def opportunity_detail(opportunity_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.view"))):
    return get_record(db, Opportunity, opportunity_id)


@router.put("/opportunities/{opportunity_id}", response_model=OpportunityOut)
def edit_opportunity(opportunity_id: int, payload: OpportunityInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = get_record(db, Opportunity, opportunity_id, lock=True)
    previous = row.assigned_to
    update_record(db, user, row, payload.model_dump(), "opportunity")
    if previous != row.assigned_to:
        sales_event(db, user, row, "opportunity", "assigned", previous)
    db.commit()
    return row


@router.patch("/opportunities/{opportunity_id}/stage", response_model=OpportunityOut)
def opportunity_stage(opportunity_id: int, payload: StageInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = update_record(db, user, get_record(db, Opportunity, opportunity_id, lock=True), payload.model_dump(), "opportunity")
    db.commit()
    return row


@router.get("/followups", response_model=Page[FollowUpOut])
def followups(lead_id: int | None = None, opportunity_id: int | None = None, assigned_to: int | None = None, status: str | None = Query(None, pattern="^(pending|completed|cancelled)$"), due: bool = False,
              offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("crm.view"))):
    query = select(FollowUp)
    for field, value in (("lead_id", lead_id), ("opportunity_id", opportunity_id), ("assigned_to", assigned_to), ("status", status)):
        if value is not None:
            query = query.where(getattr(FollowUp, field) == value)
    if due:
        query = query.where(FollowUp.status == "pending", FollowUp.due_at <= datetime.now(timezone.utc))
    return page(db, query.order_by(FollowUp.due_at, FollowUp.id), offset, limit)


@router.post("/followups", response_model=FollowUpOut, status_code=201)
def add_followup(payload: FollowUpInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    validate_links(db, payload.model_dump())
    row = FollowUp(**payload.model_dump(), created_by=user.id)
    db.add(row)
    db.flush()
    entity, entity_id = ("lead", row.lead_id) if row.lead_id else ("opportunity", row.opportunity_id)
    event = activity(db, user, entity, entity_id, "followup.created", followup_id=row.id, due_at=row.due_at)
    notify(db, row.assigned_to, "crm.assignment", "Follow-up assigned", row.subject, entity, entity_id, f"crm.followup.assignment:{event.id}")
    db.commit()
    return row


@router.put("/followups/{followup_id}", response_model=FollowUpOut)
def edit_followup(followup_id: int, payload: FollowUpInput, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = get_record(db, FollowUp, followup_id, lock=True)
    validate_links(db, payload.model_dump())
    if row.lead_id != payload.lead_id or row.opportunity_id != payload.opportunity_id:
        raise HTTPException(422, "A follow-up cannot be moved to a different sales record")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    entity, entity_id = ("lead", row.lead_id) if row.lead_id else ("opportunity", row.opportunity_id)
    activity(db, user, entity, entity_id, "followup.updated", followup_id=row.id)
    db.commit()
    return row


@router.patch("/followups/{followup_id}/status", response_model=FollowUpOut)
def followup_status(followup_id: int, payload: FollowUpState, db: Session = Depends(get_db), user: User = Depends(require_permission("crm.edit"))):
    row = get_record(db, FollowUp, followup_id, lock=True)
    if row.status != payload.status:
        row.status = payload.status
        row.completed_at = datetime.now(timezone.utc) if row.status == "completed" else None
        entity, entity_id = ("lead", row.lead_id) if row.lead_id else ("opportunity", row.opportunity_id)
        activity(db, user, entity, entity_id, "followup.status", followup_id=row.id, status=row.status)
    db.commit()
    return row
