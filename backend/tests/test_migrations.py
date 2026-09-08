from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text
import pytest

from app.database import Base
from app.utils.migrations import alembic_config
from adopt_v1 import adopt, frozen_metadata


def test_fresh_upgrade_matches_models(migrated_engine):
    with migrated_engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_populated_v1_adoption_preserves_records(db_engine):
    with db_engine.begin() as connection:
        frozen_metadata().create_all(connection)
        connection.execute(text("INSERT INTO users (id, name, username, email, hashed_password, role) VALUES (42, 'Existing', 'existing', 'existing@example.com', 'hash', 'member')"))
        connection.execute(text("INSERT INTO projects (id, name, created_by) VALUES (21, 'Legacy project', 42)"))
        connection.execute(text("INSERT INTO tasks (id, title, project_id, created_by, status, priority) VALUES (7, 'Legacy task', 21, 42, 'todo', 'medium')"))
        connection.execute(text("INSERT INTO attachments (id, task_id, uploaded_by, stored_filename, original_filename) VALUES (8, 7, 42, 'existing.pdf', 'Original.pdf')"))
        adopt(connection, stamp=True)
        config = alembic_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        assert connection.scalar(text("SELECT stored_filename FROM attachments WHERE id=8")) == "existing.pdf"
        assert connection.scalar(text("SELECT title FROM tasks WHERE id=7")) == "Legacy task"


def test_adoption_rejects_schema_drift(db_engine):
    with db_engine.begin() as connection:
        frozen_metadata().create_all(connection)
        connection.execute(text("ALTER TABLE tasks ADD COLUMN unexpected TEXT"))
        with pytest.raises(RuntimeError, match="differs"):
            adopt(connection, stamp=True)
        assert "alembic_version" not in inspect(connection).get_table_names()
