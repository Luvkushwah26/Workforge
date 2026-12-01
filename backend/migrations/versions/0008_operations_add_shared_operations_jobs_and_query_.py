"""add shared operations jobs and query indexes"""
from alembic import op
import sqlalchemy as sa


revision = '0008_operations'
down_revision = '0007_team_resources'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('due_event_receipts',
    sa.Column('event_key', sa.String(length=255), nullable=False),
    sa.Column('entity_type', sa.String(length=40), nullable=False),
    sa.Column('entity_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=60), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('event_key')
    )
    op.create_index('ix_due_receipt_entity', 'due_event_receipts', ['entity_type', 'entity_id'], unique=False)
    op.create_table('job_runs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('summary', sa.JSON(), nullable=False),
    sa.Column('error_code', sa.String(length=100), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_runs_started_at'), 'job_runs', ['started_at'], unique=False)
    op.create_index(op.f('ix_job_runs_status'), 'job_runs', ['status'], unique=False)
    op.create_index('ix_search_clients_code', 'clients', [sa.literal_column('lower(code)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_clients_name', 'clients', [sa.literal_column('lower(name)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_documents_title', 'documents', [sa.literal_column('lower(title)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_employees_code', 'employees', [sa.literal_column('lower(code)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_employees_name', 'employees', [sa.literal_column('lower(name)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_invoices_number', 'invoices', [sa.literal_column('lower(number)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_knowledge_articles_title', 'knowledge_articles', [sa.literal_column('lower(title)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_leads_name', 'leads', [sa.literal_column('lower(name)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_leads_organization', 'leads', [sa.literal_column('lower(organization)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_projects_name', 'projects', [sa.literal_column('lower(name)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_support_tickets_number', 'support_tickets', [sa.literal_column('lower(number)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_support_tickets_subject', 'support_tickets', [sa.literal_column('lower(subject)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_search_tasks_title', 'tasks', [sa.literal_column('lower(title)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})
    op.create_index('ix_task_assignee_status', 'tasks', ['assigned_to', 'status'], unique=False)
    op.create_index('ix_task_created_at', 'tasks', ['created_at'], unique=False)
    op.create_index('ix_task_deadline', 'tasks', ['deadline'], unique=False)
    op.create_index('ix_task_status_deadline', 'tasks', ['status', 'deadline'], unique=False)
    op.create_index('ix_search_users_name', 'users', [sa.literal_column('lower(name)').label('prefix')], unique=False, postgresql_ops={'prefix': 'text_pattern_ops'})


def downgrade():
    raise RuntimeError("Preserve operational run/deduplication history; use a reviewed forward correction.")
