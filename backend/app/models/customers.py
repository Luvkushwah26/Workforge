"""Customer identity and sales records; authentication remains in User."""
from sqlalchemy import Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, Index, Integer, Numeric, Sequence, String, Text, func, text
from sqlalchemy.orm import relationship

from app.database import Base

client_number = Sequence("client_number_seq", metadata=Base.metadata)


class Timestamps:
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class Client(Timestamps, Base):
    __tablename__ = "clients"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), nullable=False, unique=True)
    name = Column(String(200), nullable=False, index=True)
    legal_name = Column(String(200))
    email = Column(String(254), index=True)
    phone = Column(String(40))
    whatsapp = Column(String(40))
    address = Column(Text)
    city = Column(String(100))
    state = Column(String(100))
    postal_code = Column(String(20))
    website = Column(String(500))
    panel_url = Column(String(500))
    status = Column(String(20), nullable=False, default="active", index=True)
    joining_date = Column(Date)
    account_manager_id = Column(Integer, ForeignKey("users.id"), index=True)
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (CheckConstraint("status IN ('active', 'inactive', 'archived')", name="ck_client_status"),)


class ClientContact(Timestamps, Base):
    __tablename__ = "client_contacts"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    designation = Column(String(120))
    phone = Column(String(40))
    whatsapp = Column(String(40))
    email = Column(String(254))
    is_primary = Column(Boolean, nullable=False, default=False)
    notes = Column(Text)
    __table_args__ = (Index("uq_client_primary_contact", "client_id", unique=True, postgresql_where=text("is_primary")),)


class Product(Timestamps, Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False, unique=True)
    description = Column(Text)
    is_active = Column(Boolean, nullable=False, default=True)


class ClientInstallation(Timestamps, Base):
    __tablename__ = "client_installations"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    domain = Column(String(500))
    deployment_date = Column(Date)
    status = Column(String(20), nullable=False, default="active", index=True)
    version = Column(String(80))
    server_notes = Column(Text)
    biometric_enabled = Column(Boolean, nullable=False, default=False)
    whatsapp_enabled = Column(Boolean, nullable=False, default=False)
    mobile_app_enabled = Column(Boolean, nullable=False, default=False)
    notes = Column(Text)
    product = relationship("Product", lazy="selectin")
    __table_args__ = (CheckConstraint("status IN ('planned', 'active', 'suspended', 'retired')", name="ck_installation_status"),)


class ClientNote(Timestamps, Base):
    __tablename__ = "client_notes"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)


STAGE_CHECK = "stage IN ('new', 'contacted', 'demo_scheduled', 'demo_completed', 'proposal', 'negotiation', 'won', 'lost')"


class Lead(Timestamps, Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False, index=True)
    organization = Column(String(200), index=True)
    phone = Column(String(40))
    email = Column(String(254))
    source = Column(String(120))
    product_id = Column(Integer, ForeignKey("products.id"), index=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), index=True)
    stage = Column(String(30), nullable=False, default="new", index=True)
    expected_value = Column(Numeric(14, 2), nullable=False, default=0)
    next_follow_up = Column(DateTime(timezone=True), index=True)
    reminder_sent_for = Column(DateTime(timezone=True))
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    converted_client_id = Column(Integer, ForeignKey("clients.id"), unique=True)
    converted_at = Column(DateTime(timezone=True))
    __table_args__ = (CheckConstraint(STAGE_CHECK, name="ck_lead_stage"), CheckConstraint("expected_value >= 0", name="ck_lead_value"))


class Opportunity(Timestamps, Base):
    __tablename__ = "opportunities"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), index=True)
    product_id = Column(Integer, ForeignKey("products.id"), index=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), index=True)
    stage = Column(String(30), nullable=False, default="new", index=True)
    expected_value = Column(Numeric(14, 2), nullable=False, default=0)
    expected_close_date = Column(Date)
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (CheckConstraint(STAGE_CHECK, name="ck_opportunity_stage"), CheckConstraint("expected_value >= 0", name="ck_opportunity_value"), CheckConstraint("lead_id IS NOT NULL OR client_id IS NOT NULL", name="ck_opportunity_customer"))


class FollowUp(Timestamps, Base):
    __tablename__ = "crm_followups"
    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), index=True)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), index=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    due_at = Column(DateTime(timezone=True), nullable=False)
    reminder_sent_for = Column(DateTime(timezone=True))
    subject = Column(String(200), nullable=False)
    notes = Column(Text)
    status = Column(String(20), nullable=False, default="pending")
    completed_at = Column(DateTime(timezone=True))
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (CheckConstraint("status IN ('pending', 'completed', 'cancelled')", name="ck_followup_status"), CheckConstraint("(lead_id IS NOT NULL) <> (opportunity_id IS NOT NULL)", name="ck_followup_target"), Index("ix_followup_status_due", "status", "due_at"))
