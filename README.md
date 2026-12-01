# WorkForge

WorkForge is a business operations platform for organizing tasks, customer relationships, support, finance, and internal team workflows in one place. It extends an existing task management application while preserving its users, projects, task records, and attachments.

## What it includes

- **Work management:** projects, task lists and Kanban boards, bulk task entry, checklists, dependencies, watchers, recurring tasks, templates, and saved filters.
- **Customer operations:** client profiles and contacts, product installations, lead pipelines, follow-ups, support queues, and a secured support intake API for ClassGuru installations.
- **Finance:** subscription plans and renewals, invoices, payment records and reversals, expenses, and shared receipt storage.
- **Team and resources:** optional employee profiles, internal attendance, leave approvals, a knowledge base, shared documents, and an asset register.
- **Shared operations:** a permission-aware calendar, global search, reports and CSV exports, dashboard summaries, notifications, and scheduled reminders.

## Technology

The API uses Python 3.13, FastAPI, SQLAlchemy, Alembic, and PostgreSQL. The interface uses React, Vite, Tailwind CSS, and Vitest. File uploads use private local storage and authenticated API routes.

## Run locally

Use Python 3.13 and PostgreSQL 18. Create an isolated database and configure `backend/.env` from `backend/.env.example`. Never point development or tests at a production database.

```sh
cd backend
python -m venv .venv
# Activate the environment, then:
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

For a new installation, create the first administrator with `python seed_admin.py`. The API documentation is available at `/docs` while the backend is running. Configuration details are in [backend/.env.example](backend/.env.example).

## Checks

Run backend tests from `backend/` with `WORKFORGE_TEST_DATABASE_URL` set to a disposable PostgreSQL database:

```sh
python -m pytest
```

Run frontend checks from `frontend/`:

```sh
npm test
npm run lint
npm run build
```

## Database and files

Alembic manages schema changes. Existing V1 installations must validate and adopt the frozen baseline before upgrading; fresh databases can upgrade directly. See [migration guidance](docs/MIGRATIONS.md) and [staging, backup, and rollback instructions](docs/STAGING_RELEASE.md). Back up PostgreSQL and the uploads directory together. Existing task attachments remain available through authenticated routes.

## Further documentation

- [Task operations](docs/TASK_OPERATIONS.md)
- [ClassGuru support API](docs/CLASSGURU_SUPPORT_INTEGRATION.md)
- [Finance operations](docs/FINANCE_OPERATIONS.md)
- [Team and resources](docs/TEAM_RESOURCES.md)
- [Shared operations and reports](docs/SHARED_OPERATIONS.md)
- [Settings](docs/SETTINGS.md)
- [Security review](docs/SECURITY_REVIEW.md)

The ClassGuru application is maintained separately; this repository contains the WorkForge integration API and a PHP example client.
