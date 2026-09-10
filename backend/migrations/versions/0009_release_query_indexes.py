"""Index bounded legacy task comments and attachment pages; preserve all rows."""
from alembic import op

revision = "0009_release_indexes"
down_revision = "0008_company_settings"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_comments_task_created", "comments", ["task_id", "created_at", "id"])
    op.create_index("ix_attachments_task_id", "attachments", ["task_id", "id"])


def downgrade():
    op.drop_index("ix_attachments_task_id", table_name="attachments")
    op.drop_index("ix_comments_task_created", table_name="comments")
