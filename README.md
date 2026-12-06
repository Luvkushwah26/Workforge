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

### Run with Docker Compose

Requirements: Docker Engine or Docker Desktop with the Compose plugin. From the repository root:

```sh
cp .env.example .env
docker compose up --build -d
docker compose ps
```

Open the interactive API docs at <http://localhost:8000/docs>. The API container applies the repository's existing Alembic migrations before starting Uvicorn. To create the first local administrator, run `docker compose exec api python seed_admin.py` and follow the prompts.

| Variable | Purpose | Example in `.env.example` |
| --- | --- | --- |
| `POSTGRES_DB` | Local database name | `workforge` |
| `POSTGRES_USER` | Local database user | `workforge` |
| `POSTGRES_PASSWORD` | Local database password | `change-me-local-only` |
| `SECRET_KEY` | JWT signing secret | Placeholder; replace for your environment |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime | `480` |
| `MAX_UPLOAD_MB` | Upload size limit | `10` |
| `BUSINESS_TIMEZONE` | Business time zone | `Asia/Kolkata` |
| `CORS_ORIGINS` | Allowed browser origins | Local Vite origins |
| `DATABASE_URL` | API database connection | Derived by Compose using the three `POSTGRES_*` values and host `db` |

Useful commands:

```sh
docker compose logs -f api
docker compose exec api alembic current
docker compose down                 # Stop containers and retain database data
docker compose down -v              # Stop containers and delete database data
```

Compose places `api` and `db` on a private project network. The API reaches PostgreSQL at `db:5432`; PostgreSQL has no host port mapping. Its named `postgres_data` volume keeps database files across container recreation and ordinary `down`. The `db` healthcheck uses `pg_isready`, and `api` waits for a healthy database before applying migrations and starting. The API healthcheck uses Python's standard library to request `/health`; it does not add a package or change application code.

This is a local portfolio/development setup. It does not include TLS, production secret management, a frontend container, or automated admin creation. The `.env.example` credentials are placeholders for local use only. Back up the named volume before any destructive volume operation.

### Run without Docker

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
