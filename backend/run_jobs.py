"""Explicit scheduled worker. Never invoked by application startup."""
from app.database import SessionLocal, engine
import argparse
import json
from app.services.jobs import run_jobs
from app.utils.migrations import require_schema_current


def main():
    parser = argparse.ArgumentParser(description="Process bounded WorkForge recurrence and due reminders")
    parser.add_argument("--limit", type=int, choices=range(1, 101), default=25, metavar="1-100")
    args = parser.parse_args()
    require_schema_current(engine)
    result = run_jobs(SessionLocal, limit=args.limit)
    print(json.dumps(result))
    if result["status"] == "failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
