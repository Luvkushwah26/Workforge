"""Frozen V1 schema from 825004c. Existing databases must validate then stamp."""
from alembic import op
import sqlalchemy as sa

revision = "0001_v1"
down_revision = None
branch_labels = None
depends_on = None


def baseline_metadata():
    """Immutable snapshot also used by the adoption verifier, never app models."""
    m = sa.MetaData()
    def table(name, *columns):
        return sa.Table(name, m, sa.Column("id", sa.Integer, primary_key=True, index=True), *columns)
    def timestamp(name="created_at"):
        return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now())
    def fk(name, target, nullable=False):
        return sa.Column(name, sa.Integer, sa.ForeignKey(target), nullable=nullable)
    table("users",
          sa.Column("name", sa.String(120), nullable=False),
          sa.Column("username", sa.String(60), nullable=False, unique=True, index=True),
          sa.Column("email", sa.String(255), nullable=False, unique=True, index=True),
          sa.Column("hashed_password", sa.String(255), nullable=False),
          sa.Column("role", sa.Enum("admin", "manager", "member", name="userrole"), nullable=False),
          sa.Column("profile_picture", sa.String(500)), sa.Column("is_active", sa.Integer), timestamp())
    table("projects", sa.Column("name", sa.String(120), nullable=False, unique=True),
          sa.Column("description", sa.Text), fk("created_by", "users.id"), timestamp())
    table("categories", sa.Column("name", sa.String(80), nullable=False, unique=True),
          sa.Column("is_default", sa.Boolean), timestamp())
    table("tasks", sa.Column("title", sa.String(200), nullable=False), sa.Column("description", sa.Text),
          fk("project_id", "projects.id"), fk("category_id", "categories.id", True),
          fk("created_by", "users.id"), fk("assigned_to", "users.id", True),
          sa.Column("priority", sa.Enum("low", "medium", "high", name="taskpriority"), nullable=False),
          sa.Column("status", sa.Enum("todo", "in_progress", "done", name="taskstatus"), nullable=False),
          sa.Column("deadline", sa.DateTime(timezone=True)), timestamp(), timestamp("updated_at"))
    table("comments", fk("task_id", "tasks.id"), fk("user_id", "users.id"),
          sa.Column("content", sa.Text, nullable=False), timestamp())
    table("attachments", fk("task_id", "tasks.id"), fk("uploaded_by", "users.id"),
          sa.Column("stored_filename", sa.String(255), nullable=False),
          sa.Column("original_filename", sa.String(255), nullable=False),
          sa.Column("file_type", sa.String(100)), sa.Column("file_size", sa.BigInteger), timestamp())
    return m


def upgrade():
    # Frozen historical metadata, deliberately checkfirst=False: refuse accidental adoption.
    baseline_metadata().create_all(op.get_bind(), checkfirst=False)


def downgrade():
    raise RuntimeError("V1 baseline teardown is forbidden. Restore a verified backup instead.")
