"""Read-only schema checks; never create application tables at startup."""
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory


def alembic_config():
    return Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))


def require_schema_current(engine):
    expected = set(ScriptDirectory.from_config(alembic_config()).get_heads())
    with engine.connect() as connection:
        current = set(MigrationContext.configure(connection).get_current_heads())
    if current != expected:
        raise RuntimeError("Database migration required. See docs/MIGRATIONS.md before running Alembic.")
