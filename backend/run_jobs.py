"""Explicit scheduled worker. Never invoked by application startup."""
from app.database import SessionLocal, engine
from app.services.recurrence import generate_due_tasks
from app.services.customers import notify_due_followups
from app.services.finance import notify_due_finance
from app.utils.migrations import require_schema_current


def main():
    require_schema_current(engine)
    with SessionLocal.begin() as db:
        count = generate_due_tasks(db)
        followups = notify_due_followups(db)
        finance = notify_due_finance(db)
    print(f"Created {count} recurring task occurrences")
    print(f"Processed {followups} due CRM reminders")
    print(f"Processed {finance} due subscription/invoice reminders")


if __name__ == "__main__":
    main()
