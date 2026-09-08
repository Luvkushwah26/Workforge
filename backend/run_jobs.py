"""Explicit scheduled worker. Never invoked by application startup."""
from app.database import SessionLocal, engine
from app.services.recurrence import generate_due_tasks
from app.utils.migrations import require_schema_current


def main():
    require_schema_current(engine)
    with SessionLocal.begin() as db:
        count = generate_due_tasks(db)
    print(f"Created {count} recurring task occurrences")


if __name__ == "__main__":
    main()
