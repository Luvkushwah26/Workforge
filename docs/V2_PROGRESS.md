# WorkForge V2 Progress

Updated: 2026-09-08. **V2 is incomplete. This is an isolated development checkpoint, not deployable release approval.**

## Workspace and safety

- Checkout: `C:/Users/Luv Kushwah/Documents/Codex/2026-09-08/i-2/outputs/WorkForge`.
- Branch: `dev-v2`, based on original repository revision `825004c`.
- Original source: `D:/Programming/WorkForge`; clean when inspected. Its checkout, production and production settings remain unchanged. No push/deployment occurred.
- Supplied `AGENTS.md` copied into checkout and read. Plan: `docs/V2_IMPLEMENTATION_PLAN.md` (full V2 scope retained).
- Production was never accessed. The user subsequently authorized a dedicated disposable Neon development branch; all database validation used that branch. Credentials are local, outside this repository, and are not included in evidence.

## PostgreSQL validation gate — passed

Validated on the authorized disposable PostgreSQL **18.6** branch on 2026-09-08. Its initial public schema was an unversioned V1 copy. Read-only inspection and frozen `0001_v1` adoption validation passed before stamping. Then `alembic current`, baseline adoption, `upgrade head`, and `current` completed through `0002_platform` and `0003_task_v2`. No unexpected drift was ignored.

| V1 table | Before | After upgrade and rollback of API smoke data |
| --- | ---: | ---: |
| users | 3 | 3 |
| projects | 1 | 1 |
| categories | 6 | 6 |
| tasks | 12 | 12 |
| comments | 0 | 0 |
| attachments | 0 | 0 |

Primary-key sanity passed; foreign-key orphan counts were zero. In-memory comparisons confirmed all original row values unchanged (only counts/booleans recorded). A separate populated synthetic V1 adoption test preserves task and attachment IDs/metadata. Fresh schema upgrades and metadata drift checks pass. Startup succeeds at head and refuses an outdated schema with a clear migration-required error.

Seed inspection: 3 roles, 43 permissions, 6 categories, 4 task templates; zero duplicate keys. Applying `upgrade head` again is a no-op. Existing V1 categories are retained. Tests create and remove only unique namespaces after checking the explicitly authorized development host/database. Neon transaction pooling required `SET LOCAL search_path` per transaction; stale connection cleanup required `pool_pre_ping`.

## Implemented code (validation limits below)

### M1 â€” migration/test foundation, awaiting PostgreSQL validation

- Frozen V1 baseline `0001_v1`, independent of evolving app models; fresh-create path refuses implicit adoption.
- `adopt_v1.py` validates existing tables/types/nullability/indexes/uniques/FKs/PKs/enum labels before optional stamp. V1 table count is six.
- Startup and seed_admin require current Alembic revision; no application startup create_all or seeding.
- Additive `0002_platform`, `0003_task_v2`; destructive baseline/V2 downgrades refuse teardown. Default categories, permissions/roles and four multi-task templates seeded by migration.
- Python 3.13 virtual environment, pytest/httpx, isolated PostgreSQL-schema fixtures, migration tests, Vitest/Testing Library and GitHub Actions definitions.
- `docs/MIGRATIONS.md` documents fresh/existing/future upgrades and backups. README now reflects authoritative VPS/Apache/Neon architecture.

### M2 â€” shared foundation implemented in part

- Models: roles, permissions, role_permissions, supplemental user_roles; legacy User.role remains the default role.
- Effective permission checks with explicit admin/manager/member mappings; task ownership restrictions retained. Custom role creation and user role-assignment APIs; role editing and administration UI remain pending.
- Structured activity and audit records; login success/failure audits without secrets.
- Transactional in-app notifications with unique per-user dedupe keys; preferences and self-only notification read APIs.
- Frontend Light/Dark/System, five accents, per-user persistence/cache, early theme application; appearance settings and notification center/activity page.
- Responsive sidebar with grouped navigation to implemented screens; dialog name/focus trap/Escape handling.
- Pending: role editor, full settings, all legacy router permission migration/audits, unread badge outside notification page, notification link reauthorization after role changes. Desktop/mobile smoke passed for the implemented flows.

### M3 â€” task V2 implementation awaiting integration validation

- Independent multi-task composer: add/duplicate/remove rows, all task fields, count-aware submit, row errors and retained forms on failure.
- Additive atomic `POST /tasks/bulk` and `PATCH /tasks/bulk`; foreign-key/active-assignee validation and task events/assignment notifications. Single-task creation/update routes share services.
- Opt-in task API pagination and total header; frontend list pagination, saved filters, selection/status/assignee/priority/category bulk actions, independently paginated Kanban columns with drag/drop and accessible status selects.
- Checklist/progress/order, dependency self/cycle prevention and completion blocking, watchers, reusable tags, recurrence configuration, task templates and saved-filter APIs.
- Explicit recurrence worker with row locks and unique occurrence records; monthly anchor preservation and bounded catch-up. No startup generation or scheduler installed.
- Task comments notify watchers/assignee/creator excluding actor; dashboard now reads stored task activity.
- Pending: further concurrent-request stress coverage; checklist ID-preserving updates if needed; template editing UI and richer searchable selectors; tag filters; profile activity conversion; assignment-role checks in all frontend controls; recurrence failure isolation for inactive assignees. Dependency changes and task completion now share a transaction advisory lock; regression coverage rejects an unfinished blocker on a completed task. No shared calendar yet.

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

- Backend: `python -m pytest -x --tb=line -q -p no:cacheprovider`: **23 passed, 0 skipped**, 340.77 seconds, Python 3.13.15 against real development PostgreSQL. Cache disabled for a local filesystem cache restriction. Existing dependency deprecation warnings remain.
- Includes fresh/head metadata comparison, populated V1 adoption, drift rejection without stamp, head/outdated startup, seeds/no-op upgrade, role denials, transactional bulk tasks, dependencies, recurrence and platform/task response regressions.
- Additional API smoke against the copied V1 development schema: **41 checks passed** across admin/manager/member login, existing task list, single/bulk creation, update, comments, checklist, dependencies, watchers, tags, saved filters, notifications, theme preferences and legacy RBAC denials. Synthetic records rolled back; original counts rechecked.
- `alembic check`: passed, no metadata drift at `0003_task_v2`.
- Frontend `npm test`: **5 passed**; `npm run lint`: **0 warnings/errors**; `npm run build`: passed.
- Running Vite and Uvicorn together with Edge/Playwright on a separate synthetic development schema: login, independent two-task creation, Kanban status, checklist completion, following, persisted theme/accent after reload, and mobile navigation passed; no page errors or mobile horizontal overflow. Fixed shared form labels so controls have stable accessible names and retain common styling.
- Fixed PostgreSQL response serialization after commit for saved filters/templates/recurrence, and serialized dependency/completion changes. Regression tests included.
- Local redacted evidence/scripts live outside Git under `../../../work/` (`v2-db-before.json`, `v2-db-after.json`, `v2-db-validated.json`, `v2-api-smoke.json`, `v2-browser-smoke.json`). They contain no copied record content or credentials.
- Prior commits: `a0d6ace`, `22378ed`, `a472ea6`, `19c7b4a`. The validated gate fixes are the next coherent commit. Remote CI, release security audit and production deployment have not run.

## Resume commands and next work

1. Read AGENTS.md and this file; inspect `git status --short --branch` and `git log -10 --oneline` before touching unfinished work.
2. Keep the authorized test URL in process environment or local untracked configuration only. Set `WORKFORGE_TEST_AUTHORIZED_TARGET` to the exact disposable `hostname/database` for a remote database. Do not load production configuration.
3. From backend run `.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider`; from frontend run `npm test`, `npm run lint`, `npm run build`.
4. The existing development public schema is already at `0003_task_v2`; do **not** adopt/stamp V1 again. Future revisions use `alembic upgrade head` after review.
5. Current milestone: M1/M2/M3 database validation checkpoint complete. Next: **M4 Clients/CRM**, then M5–M9. Remaining M2/M3 polish above is still required for release.
