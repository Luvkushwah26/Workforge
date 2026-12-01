"""Validate an existing V1 schema, optionally stamp it. Never create V1 tables."""
import argparse
import importlib.util
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from app.database import engine
from app.utils.migrations import alembic_config


def frozen_metadata():
    path = Path(__file__).parent / "migrations/versions/0001_v1_baseline.py"
    spec = importlib.util.spec_from_file_location("v1_baseline", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.baseline_metadata()


def validate_v1(connection):
    metadata = frozen_metadata()
    inspector = inspect(connection)
    existing = set(inspector.get_table_names()) - {"alembic_version"}
    if existing != set(metadata.tables):
        raise RuntimeError("V1 table set differs from baseline; review schema before adoption.")
    context = MigrationContext.configure(connection, opts={"compare_type": True})
    differences = compare_metadata(context, metadata)
    # PostgreSQL ENUM label changes are not reliably detected by autogenerate.
    enums = {e["name"]: e["labels"] for e in inspector.get_enums()}
    for table in metadata.tables.values():
        for column in table.columns:
            if hasattr(column.type, "enums") and enums.get(column.type.name) != column.type.enums:
                differences.append(("enum_labels", column.type.name))
        if inspector.get_pk_constraint(table.name)["constrained_columns"] != ["id"]:
            differences.append(("primary_key", table.name))
    if differences:
        raise RuntimeError(f"Schema differs from V1 baseline ({len(differences)} differences); no stamp performed.")


def adopt(connection, stamp=False):
    context = MigrationContext.configure(connection)
    if context.get_current_heads():
        raise RuntimeError("Database already has an Alembic revision; use the normal upgrade workflow.")
    validate_v1(connection)
    if stamp:
        config = alembic_config()
        config.attributes["connection"] = connection
        command.stamp(config, "0001_v1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stamp", action="store_true", help="Stamp only after successful schema validation")
    args = parser.parse_args()
    with engine.begin() as connection:
        adopt(connection, args.stamp)
    print("V1 schema validated" + (" and stamped." if args.stamp else "; no changes made."))
