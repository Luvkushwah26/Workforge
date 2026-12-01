from sqlalchemy import BigInteger, Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, JSON, String, Text

from app.database import Base
from app.models.customers import Timestamps


class DocumentCategory(Timestamps, Base):
    __tablename__ = "document_categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)


class Document(Timestamps, Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    entity_type = Column(String(40), nullable=False)
    entity_id = Column(Integer)
    category_id = Column(Integer, ForeignKey("document_categories.id"), index=True)
    title = Column(String(255), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    content_type = Column(String(100))
    size = Column(BigInteger)
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    tags = Column(JSON, nullable=False, default=list)
    details = Column(JSON, nullable=False, default=dict)
    notes = Column(Text)
    is_internal = Column(Boolean, nullable=False, default=True)
    legacy_attachment_id = Column(Integer, ForeignKey("attachments.id", ondelete="SET NULL"), unique=True)
    deleted_at = Column(DateTime(timezone=True))
    __table_args__ = (Index("ix_document_entity", "entity_type", "entity_id"), Index("ix_document_deleted_created", "deleted_at", "created_at"), CheckConstraint("size IS NULL OR size >= 0", name="ck_document_size"), CheckConstraint("(entity_type = 'company' AND entity_id IS NULL) OR (entity_type <> 'company' AND entity_id IS NOT NULL)", name="ck_document_entity"))
