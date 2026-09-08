from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, JSON, Sequence, String, Text, UniqueConstraint

from app.database import Base
from app.models.customers import Timestamps

ticket_number = Sequence("ticket_number_seq", metadata=Base.metadata)


class SupportCategory(Timestamps, Base):
    __tablename__ = "support_categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    sla_hours = Column(Integer, nullable=False, default=24)
    is_active = Column(Boolean, nullable=False, default=True)
    __table_args__ = (CheckConstraint("sla_hours BETWEEN 1 AND 8760", name="ck_support_category_sla"),)


class IntegrationCredential(Timestamps, Base):
    __tablename__ = "integration_credentials"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    public_id = Column(String(32), nullable=False, unique=True)
    secret_hash = Column(String(64), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    expires_at = Column(DateTime(timezone=True))
    last_used_at = Column(DateTime(timezone=True))
    rate_window = Column(DateTime(timezone=True))
    request_count = Column(Integer, nullable=False, default=0)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)


class SupportTicket(Timestamps, Base):
    __tablename__ = "support_tickets"
    id = Column(Integer, primary_key=True)
    number = Column(String(32), nullable=False, unique=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    subject = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    category_id = Column(Integer, ForeignKey("support_categories.id"), nullable=False, index=True)
    priority = Column(String(20), nullable=False, default="normal")
    status = Column(String(30), nullable=False, default="open")
    assigned_to = Column(Integer, ForeignKey("users.id"), index=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    source = Column(String(30), nullable=False, default="internal")
    source_metadata = Column(JSON, nullable=False, default=dict)
    contact = Column(JSON, nullable=False, default=dict)
    sla_due_at = Column(DateTime(timezone=True), index=True)
    resolved_at = Column(DateTime(timezone=True))
    first_response_at = Column(DateTime(timezone=True))
    integration_credential_id = Column(Integer, ForeignKey("integration_credentials.id"))
    external_request_id = Column(String(120))
    request_digest = Column(String(64))
    __table_args__ = (CheckConstraint("status IN ('open', 'assigned', 'in_progress', 'waiting_for_client', 'resolved', 'closed')", name="ck_support_status"), CheckConstraint("priority IN ('low', 'normal', 'high', 'urgent')", name="ck_support_priority"), UniqueConstraint("client_id", "external_request_id", name="uq_support_external_request"), Index("ix_support_status_assignee", "status", "assigned_to"))


class TicketMessage(Timestamps, Base):
    __tablename__ = "ticket_messages"
    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"))
    content = Column(Text, nullable=False)
    is_internal = Column(Boolean, nullable=False, default=False)
    source = Column(String(30), nullable=False, default="internal")
    __table_args__ = (Index("ix_ticket_message_visibility", "ticket_id", "is_internal", "id"),)
