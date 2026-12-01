from sqlalchemy import Boolean, CheckConstraint, Column, Date, ForeignKey, Index, Integer, JSON, Numeric, Sequence, String, Text, UniqueConstraint
from app.database import Base
from app.models.customers import Timestamps

asset_number = Sequence("asset_number_seq", metadata=Base.metadata)


class KnowledgeCategory(Timestamps, Base):
    __tablename__ = "knowledge_categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)


class KnowledgeArticle(Timestamps, Base):
    __tablename__ = "knowledge_articles"
    id = Column(Integer, primary_key=True)
    title = Column(String(250), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("knowledge_categories.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="draft", index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    tags = Column(JSON, nullable=False, default=list)
    __table_args__ = (CheckConstraint("status IN ('draft','published','archived')", name="ck_knowledge_status"),)


class TicketKnowledge(Timestamps, Base):
    __tablename__ = "ticket_knowledge_links"
    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id"), nullable=False, index=True)
    article_id = Column(Integer, ForeignKey("knowledge_articles.id"), nullable=False, index=True)
    linked_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (UniqueConstraint("ticket_id", "article_id", name="uq_ticket_knowledge"),)


class AssetCategory(Timestamps, Base):
    __tablename__ = "asset_categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)


class Asset(Timestamps, Base):
    __tablename__ = "assets"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), nullable=False, unique=True)
    name = Column(String(200), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("asset_categories.id"), nullable=False, index=True)
    provider = Column(String(200))
    reference = Column(String(250), index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), index=True)
    start_date = Column(Date)
    expiry_date = Column(Date)
    cost = Column(Numeric(14, 2))
    currency = Column(String(3), nullable=False, default="INR")
    status = Column(String(20), nullable=False, default="active")
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','in_stock','maintenance','retired','lost')", name="ck_asset_status"),
        CheckConstraint("cost IS NULL OR cost >= 0", name="ck_asset_cost"),
        CheckConstraint("expiry_date IS NULL OR start_date IS NULL OR expiry_date >= start_date", name="ck_asset_dates"),
        Index("ix_asset_status_expiry", "status", "expiry_date"),
    )
