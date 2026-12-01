"""Operational run history and indexes for bounded cross-module reads."""
from sqlalchemy import Column, DateTime, Index, Integer, JSON, String, func
from app.database import Base
from app.models.customers import Client, Lead
from app.models.documents import Document
from app.models.finance import Invoice
from app.models.project import Project
from app.models.resources import KnowledgeArticle
from app.models.support import SupportTicket
from app.models.task import Task
from app.models.platform import ActivityLog
from app.models.team import Employee
from app.models.user import User


class JobRun(Base):
    __tablename__ = "job_runs"
    id = Column(Integer, primary_key=True)
    status = Column(String(20), nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    finished_at = Column(DateTime(timezone=True))
    summary = Column(JSON, nullable=False, default=dict)
    error_code = Column(String(100))


class DueEventReceipt(Base):
    __tablename__ = "due_event_receipts"
    event_key = Column(String(255), primary_key=True)
    entity_type = Column(String(40), nullable=False)
    entity_id = Column(Integer, nullable=False)
    kind = Column(String(60), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    __table_args__ = (Index("ix_due_receipt_entity", "entity_type", "entity_id"),)


# Prefix lookups use the same lower(expression) and pattern operator class.
SEARCH_COLUMNS = [(Task, "title"), (Project, "name"), (Client, "name"), (Client, "code"),
    (Lead, "name"), (Lead, "organization"), (SupportTicket, "number"), (SupportTicket, "subject"),
    (User, "name"), (Employee, "name"), (Employee, "code"), (Invoice, "number"),
    (KnowledgeArticle, "title"), (Document, "title")]
for model, column in SEARCH_COLUMNS:
    expression = func.lower(getattr(model, column)).label("prefix")
    Index(f"ix_search_{model.__tablename__}_{column}", expression, postgresql_ops={"prefix": "text_pattern_ops"})

Index("ix_task_status_deadline", Task.status, Task.deadline)
Index("ix_task_deadline", Task.deadline)
Index("ix_task_assignee_status", Task.assigned_to, Task.status)
Index("ix_task_created_at", Task.created_at)
Index("ix_invoice_issue_date", Invoice.issue_date)
Index("ix_support_created_at", SupportTicket.created_at)
Index("ix_support_resolved_at", SupportTicket.resolved_at)
Index("ix_client_created_at", Client.created_at)
Index("ix_lead_created_at", Lead.created_at)
Index("ix_activity_entity_action_created", ActivityLog.entity_type, ActivityLog.action, ActivityLog.created_at)
