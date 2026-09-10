"""Add issuer snapshots and report date indexes without changing existing values.

Revision ID: 0008_company_settings
Revises: 0008_operations
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_company_settings"
down_revision = "0008_operations"
branch_labels = None
depends_on = None


def upgrade():
    # NULL preserves the historical WorkForge issuer on existing invoices.
    op.add_column("invoices", sa.Column("issuer_snapshot", sa.JSON(), nullable=True))
    op.create_index("ix_invoice_issue_date", "invoices", ["issue_date"])
    op.create_index("ix_support_created_at", "support_tickets", ["created_at"])
    op.create_index("ix_support_resolved_at", "support_tickets", ["resolved_at"])
    op.create_index("ix_client_created_at", "clients", ["created_at"])
    op.create_index("ix_lead_created_at", "leads", ["created_at"])
    op.create_index("ix_activity_entity_action_created", "activity_logs", ["entity_type", "action", "created_at"])


def downgrade():
    raise RuntimeError("Issuer history must be retained. Restore a verified backup into a separate database or use a reviewed forward correction.")
