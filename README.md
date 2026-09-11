# Guru GlobalHQ

The public product brand is Guru GlobalHQ. This branding-only update follows validated release candidate `f0e6150`; it requires no database migration. Existing domains, environment variables, integration identifiers and financial issuer history remain unchanged. See [branding inventory and validation](docs/BRANDING_RENAME.md) for the retained identifiers and release evidence.

Internal business operations application built with FastAPI, SQLAlchemy, PostgreSQL, React, Vite and Tailwind CSS v4. V2 extends the existing V1 application with customers/CRM, helpdesk, subscriptions/finance, team/resources and shared operations. V1 authentication, task APIs and attachment records remain compatible. See the [requirement audit](docs/V2_FINAL_AUDIT.md), [implementation plan](docs/V2_IMPLEMENTATION_PLAN.md) and [exact progress](docs/V2_PROGRESS.md) for the tested `dev-v2` checkpoint.

## Current production architecture

- Frontend: https://workforge.classguru.co.in — Vite static build served by Apache on a Linux VPS managed through aaPanel.
- Backend: https://workforge-api.classguru.co.in — Python 3.13/FastAPI behind Apache reverse proxy on that VPS.
- Database: Neon PostgreSQL 18.6. The separate VPS PostgreSQL 18 instance on port 5433 is **not** the production database.
- Uploads: local VPS storage; preserve and back up these files alongside database backups.

Render/Vercel instructions and configuration files are historical. They are not the current deployment architecture. This development effort does not deploy, change production settings, or migrate production away from Neon.

## Development setup

Use Python 3.13, Node.js 24 and a separate development PostgreSQL database. Never point development migrations or tests at production.

From `backend/`:

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Copy `backend/.env.example` to `backend/.env` and configure development values. From a fresh development database, run:

```sh
alembic upgrade head
python seed_admin.py
uvicorn app.main:app --reload
```

For an existing V1 database, follow [MIGRATIONS.md](docs/MIGRATIONS.md) **before** upgrading. Startup now checks the Alembic revision and does not create or alter tables. The baseline adoption tool validates existing schema before stamping; rehearse on a disposable restored copy. The V1 adoption path has been rehearsed on an authorized disposable development copy; production has not been accessed.

From `frontend/`:

```sh
npm ci
npm run dev
npm run build
npm run preview
```

Vite serves development on port 5173; the API defaults to port 8000. Open `/docs` on the backend for API documentation. Production frontend output is `frontend/dist/`.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Backend JWT signing secret; generate separately per environment. |
| `DATABASE_URL` | Environment-specific PostgreSQL connection URL. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime; 1–1440 minutes, default 480. |
| `ALGORITHM` | JWT HMAC algorithm; HS256 (default), HS384 or HS512. |
| `UPLOAD_DIR` | Existing local attachment storage; default `../uploads` relative to backend. |
| `MAX_UPLOAD_MB` | Per-file limit, 1–100 MiB, default 10; complete requests are bounded to this value plus 1 MiB. |
| `BUSINESS_TIMEZONE` | Business date boundary for finance, renewals and internal attendance; default Asia/Kolkata. |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins. |
| `VITE_API_URL` | Frontend API base URL; public value, never a secret. |
| `WORKFORGE_TEST_DATABASE_URL` | Explicit disposable PostgreSQL test database. |
| `WORKFORGE_TEST_AUTHORIZED_TARGET` | Exact disposable `hostname/database` authorization for remote test targets. |

Do not commit `.env`, credentials, database dumps or runtime uploads. Run the backend from `backend/` so existing relative upload paths remain valid.

## Testing

```sh
# backend/, with WORKFORGE_TEST_DATABASE_URL set to a disposable PostgreSQL database
python -m pytest
# frontend/
npm test
npm run lint
npm run build
```

Backend database fixtures create a unique schema in the explicitly supplied test database and remove only that schema afterward. Fixtures accept a loopback `workforge_test*` database or an explicitly authorized remote target matching `WORKFORGE_TEST_AUTHORIZED_TARGET=hostname/database`. They never infer permission to use production. Without the test URL, database tests are reported as skipped, **not passed**. Migration coverage includes fresh upgrade, populated V1 adoption and drift rejection. GitHub Actions is configured with disposable PostgreSQL 18 and Python 3.13; that workflow has not been run remotely during this task.

## V2 task APIs and worker

`POST /tasks/` retains the V1 contract. `POST /tasks/bulk` accepts `{ "tasks": [...] }` with 1–100 independent task payloads. Validation errors identify zero-based row/field locations; database writes, activity records and notifications share one transaction. `PATCH /tasks/bulk` applies a validated change to selected IDs atomically.

`GET /tasks/` retains its array response and supports opt-in `offset`/`limit` pagination; `X-Total-Count` supplies the total. The V2 list and Kanban use bounded pages. Existing consumers without a limit retain their V1 collection behavior.

Task Settings provides template create/edit/remove; applying a template creates independent task rows. Project references can be chosen at application time. The list supports exact reusable tag filters and per-user saved filters. Growing project/user selectors and task comments/files use bounded pages. See [TASK_OPERATIONS.md](docs/TASK_OPERATIONS.md).

Recurring tasks and due notifications use explicit `python run_jobs.py --limit 25` runs, never application startup. Transaction locks, occurrence keys and durable receipts prevent duplicate generation. A run creates at most one occurrence per due rule, for up to 100 rules; repeated runs catch up boundedly. See [SCHEDULER.md](docs/SCHEDULER.md) for the single future operator-managed invocation, batch bounds, safe failure recovery and run history.

## Release and integration status

M1–M8 are complete and committed; M9 release validation is recorded in [V2_FINAL_AUDIT.md](docs/V2_FINAL_AUDIT.md). That document is the release assessment, and [V2_PROGRESS.md](docs/V2_PROGRESS.md) records exact results and commits. Follow [STAGING_RELEASE.md](docs/STAGING_RELEASE.md) for isolated staging, backup/restore and rollback validation; local validation does not authorize production deployment. No ClassGuru source or production secrets are included.

Before any separately authorized release, test database and uploads restoration together, rehearse V1 adoption and upgrade, run all tests/builds, review PostgreSQL locks/backfills, and prepare a rollback or forward-fix plan. M5 replaces public upload serving with authenticated routes. Apply the [attachment transition guide](docs/ATTACHMENT_TRANSITION.md), including preventing Apache from serving storage directly.

## Support, documents and ClassGuru

Support queues, assignment, replies, private staff notes, attachments and activity are linked to Clients. The Documents module shares the existing upload directory and keeps legacy task records/files accessible through authenticated APIs. Removal retains storage inventory for recovery. Client profiles expose documents and integration credential management.

The external ClassGuru API uses per-client credentials, explicit client scoping, rate limits and idempotent ticket creation. See the [exact API contract](docs/CLASSGURU_SUPPORT_INTEGRATION.md) and [PHP integration example](examples/classguru_support.php). Keys are displayed only at issuance/rotation and stored as hashes. The separate ClassGuru application has not been modified.

## Subscriptions and finance

M6 implementation adds plans, agreement history/renewals, invoices and line items, payments/reversals, expenses and shared receipts. Read [Finance Operations](docs/FINANCE_OPERATIONS.md) for decimal-string payloads, rounding, invoice finalization, payment references/idempotency, cancellation and reminder semantics. The current development head is `0009_release_indexes`; upgrades preserve earlier table values. Company issuer details are snapshotted on issued invoices; existing invoices retain their prior WorkForge representation.

## Clients and CRM

Client profiles support contacts, product installations, notes and linked tasks. Sequence-generated client codes may have gaps. Archive/restore retains history. CRM includes leads, opportunities, a pipeline and scheduled follow-ups. Conversion preserves the lead, links opportunities and returns the same client on retries. Expected values use decimal strings. The explicit `python run_jobs.py` worker also processes bounded, deduplicated CRM reminders. M4 migration is `0004_customers_crm`; use normal upgrades for already-versioned databases.

## Team and resource operations

Employee profiles remain separate from login accounts. See [TEAM_RESOURCES.md](docs/TEAM_RESOURCES.md) for internal attendance, correction/leave approval, HR privacy, knowledge visibility, asset history and shared document rules. Migration `0007_team_resources` adds these modules without modifying existing V1–M6 values.

## Shared operations

The shared calendar provides month/week/day views over permitted deadlines, follow-ups, renewals, invoices and leave. Top-level search uses bounded indexed prefixes across ten resource groups. Nine report modules aggregate in SQL and export safe, permission-filtered CSV; finance remains separated by currency. The business dashboard provides role-aware summaries and partial widget recovery. Read [SHARED_OPERATIONS.md](docs/SHARED_OPERATIONS.md) for date/aggregate semantics and [SETTINGS.md](docs/SETTINGS.md) for company details, custom roles, catalogs, integration links and notification policy.
