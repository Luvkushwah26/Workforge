# WorkForge V2 Progress

Updated: 2026-09-08. **V2 is incomplete. This is an isolated development checkpoint, not deployable release approval.**

## Workspace and safety

- Checkout: `C:/Users/Luv Kushwah/Documents/Codex/2026-09-08/i-2/outputs/WorkForge`.
- Branch: `dev-v2`, based on original repository revision `825004c`.
- Original source: `D:/Programming/WorkForge`; clean when inspected. Its checkout, production and production settings remain unchanged. No push/deployment occurred.
- Supplied `AGENTS.md` copied into checkout and read. Plan: `docs/V2_IMPLEMENTATION_PLAN.md` (full V2 scope retained).
- No database connection, schema change, seed or test was run against production or any other PostgreSQL instance. Only offline SQL generation ran.

## Required database gate

No development/test DATABASE_URL was supplied and no PostgreSQL runtime was found in the available local environment. Asked the user whether to create a disposable local PostgreSQL instance or use a supplied development-only URL; answer is pending. `AGENTS.md` requires asking for a development database before schema-changing commands. Do not infer permission from elapsed time or use production configuration.

Next action: obtain that choice, then provision/use an explicitly disposable PostgreSQL database named `workforge_test*`, set `WORKFORGE_TEST_DATABASE_URL`, and run all backend tests. Do not move into the large customer/finance/HR schema milestones before verifying the baseline on PostgreSQL.

## Implemented code (validation limits below)

### M1 — migration/test foundation, awaiting PostgreSQL validation

- Frozen V1 baseline `0001_v1`, independent of evolving app models; fresh-create path refuses implicit adoption.
- `adopt_v1.py` validates existing tables/types/nullability/indexes/uniques/FKs/PKs/enum labels before optional stamp. V1 table count is six.
- Startup and seed_admin require current Alembic revision; no application startup create_all or seeding.
- Additive `0002_platform`, `0003_task_v2`; destructive baseline/V2 downgrades refuse teardown. Default categories, permissions/roles and four multi-task templates seeded by migration.
- Python 3.13 virtual environment, pytest/httpx, isolated PostgreSQL-schema fixtures, migration tests, Vitest/Testing Library and GitHub Actions definitions.
- `docs/MIGRATIONS.md` documents fresh/existing/future upgrades and backups. README now reflects authoritative VPS/Apache/Neon architecture.

### M2 — shared foundation implemented in part

- Models: roles, permissions, role_permissions, supplemental user_roles; legacy User.role remains the default role.
- Effective permission checks with explicit admin/manager/member mappings; task ownership restrictions retained. Custom role creation and user role-assignment APIs; role editing and administration UI remain pending.
- Structured activity and audit records; login success/failure audits without secrets.
- Transactional in-app notifications with unique per-user dedupe keys; preferences and self-only notification read APIs.
- Frontend Light/Dark/System, five accents, per-user persistence/cache, early theme application; appearance settings and notification center/activity page.
- Responsive sidebar with grouped navigation to implemented screens; dialog name/focus trap/Escape handling.
- Pending: role editor, full settings, all legacy router permission migration/audits, unread badge outside notification page, notification link reauthorization after role changes, full mobile/browser validation.

### M3 — task V2 implementation awaiting integration validation

- Independent multi-task composer: add/duplicate/remove rows, all task fields, count-aware submit, row errors and retained forms on failure.
- Additive atomic `POST /tasks/bulk` and `PATCH /tasks/bulk`; foreign-key/active-assignee validation and task events/assignment notifications. Single-task creation/update routes share services.
- Opt-in task API pagination and total header; frontend list pagination, saved filters, selection/status/assignee/priority/category bulk actions, independently paginated Kanban columns with drag/drop and accessible status selects.
- Checklist/progress/order, dependency self/cycle prevention and completion blocking, watchers, reusable tags, recurrence configuration, task templates and saved-filter APIs.
- Explicit recurrence worker with row locks and unique occurrence records; monthly anchor preservation and bounded catch-up. No startup generation or scheduler installed.
- Task comments notify watchers/assignee/creator excluding actor; dashboard now reads stored task activity.
- Pending: PostgreSQL integration/concurrency testing; checklist ID-preserving updates if needed; template editing UI and richer searchable selectors; tag filters; profile activity conversion; assignment-role checks in all frontend controls; recurrence failure isolation for inactive assignees; browser smoke tests. Dependency mutation concurrency is serialized; completion-vs-new-dependency race still needs a test/review. No shared calendar yet.

## Remaining full scope

| Milestone | Exact pending work |
| --- | --- |
| M4 Clients/CRM | Client/contact models and APIs, sequence codes, archive behavior, products/installations/catalog, client tabs; leads/opportunities/followups/pipeline/conversion and history; tests. |
| M5 Support/documents | Tickets/queues/messages/internal notes/SLA/assignment, safe per-client integration authentication/idempotency, PHP sample and CLASSGURU_SUPPORT_INTEGRATION.md; reusable document storage and legacy attachment migration/access checks; tests. Existing public uploads mount remains V1 behavior and must be addressed. |
| M6 Subscription/finance | Plans/subscriptions/history/renewals, expiry reminders; decimal invoices/items/payments/balances/status/print; expenses/categories/receipts; API/UI/tests. |
| M7 Team/resources | Optional employee profiles, attendance/check-in/out/corrections/approvals/month summaries, configurable leave types/workflow; knowledge articles/linking, asset register; API/UI/tests. |
| M8 Shared operations | Permission-filtered bounded calendar/search; SQL aggregate reports and safe CSV; complete business dashboard; general/company/module/integration/security settings; durable due-event jobs for support/CRM/subscription/invoice/leave notifications; tests. |
| M9 Release readiness | Full requirement audit, PostgreSQL upgrade and drift rehearsal, concurrency/security review, browser/mobile validation, all tests/builds, complete deployment/backup/operator docs. No deployment authorized. |

## Validation evidence

- Commits: `a0d6ace` full implementation plan; `22378ed` migration/platform/task backend checkpoint; `a472ea6` frontend task/theme checkpoint. These are development commits; database validation remains pending.

- Python 3.13.15 available in `backend/.venv`; production runtime remains Python 3.13.
- `python -m pytest`: 6 unit/contract tests passed; 12 database-backed tests explicitly skipped without WORKFORGE_TEST_DATABASE_URL. No PostgreSQL integration test is claimed passed.
- `alembic upgrade head --sql`: passed offline through `0003_task_v2`; **not evidence that migrations execute correctly on PostgreSQL**.
- `npm test`: 4 passed (multi-task independence, invalid batch retention, theme isolation/system mode, modal keyboard behavior).
- `npm run lint`: passed with no warnings in final run.
- `npm run build`: passed, Vite production output generated locally.
- `git diff --check`: passed; normal Windows LF/CRLF notices only.
- No actual backend API/database smoke or browser session against a running V2 backend yet. Existing dependency deprecation warnings remain; package security upgrades have not been audited in this checkpoint.

## Resume commands

1. Read AGENTS.md and this file; `git status --short --branch`, `git log -5 --oneline`.
2. Resolve the required database gate above. Test URL must be stored in process environment/local untracked configuration, never committed.
3. From backend: `.\.venv\Scripts\python.exe -m pytest` (Windows). On a new machine recreate Python 3.13 environment with `requirements-dev.txt`.
4. From frontend: `npm ci`, `npm test`, `npm run lint`, `npm run build`.
5. Fix failing PostgreSQL migrations/APIs, add missing M2/M3 critical cases, commit the verified milestone and update this file.
6. Next product milestone: M4 Clients and CRM. Then continue M5–M9; the complete V2 scope is still required.
