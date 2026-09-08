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

### M1 — migration/test foundation validated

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
- Pending: role editor, full settings, all legacy router permission migration/audits, unread badge outside notification page, notification link reauthorization after role changes. Desktop/mobile smoke passed for the implemented flows.

### M3 — core task V2 validated; remaining polish tracked below

- Independent multi-task composer: add/duplicate/remove rows, all task fields, count-aware submit, row errors and retained forms on failure.
- Additive atomic `POST /tasks/bulk` and `PATCH /tasks/bulk`; foreign-key/active-assignee validation and task events/assignment notifications. Single-task creation/update routes share services.
- Opt-in task API pagination and total header; frontend list pagination, saved filters, selection/status/assignee/priority/category bulk actions, independently paginated Kanban columns with drag/drop and accessible status selects.
- Checklist/progress/order, dependency self/cycle prevention and completion blocking, watchers, reusable tags, recurrence configuration, task templates and saved-filter APIs.
- Explicit recurrence worker with row locks and unique occurrence records; monthly anchor preservation and bounded catch-up. No startup generation or scheduler installed.
- Task comments notify watchers/assignee/creator excluding actor; dashboard now reads stored task activity.
- Pending: further concurrent-request stress coverage; checklist ID-preserving updates if needed; template editing UI and richer searchable selectors; tag filters; profile activity conversion; assignment-role checks in all frontend controls; recurrence failure isolation for inactive assignees. Dependency changes and task completion now share a transaction advisory lock; regression coverage rejects an unfinished blocker on a completed task. No shared calendar yet.

### M4 — Clients and CRM implemented and validated

- Additive frozen `0004_customers_crm`: clients, contacts, configurable product catalog, installations, notes, leads, opportunities and follow-ups; optional indexed task/client FK. Original V1 tables/records preserved.
- Sequence-generated `CG-0001` style codes independent of primary keys; archive/restore with audit, no destructive client deletion; serialized primary-contact updates and partial unique index.
- Paginated searchable clients and sales lists; client Overview/Contacts/Products/Tasks/Notes/Activity sections, account editing, installations and catalog settings. Support/subscription/finance/document tabs follow their owning milestones.
- Separate leads/opportunities, eight-stage pipeline, follow-up scheduling/rescheduling/completion, atomic repeat-safe conversion linking contacts/opportunities and preserving lead history.
- Bounded deduplicated due-reminder processing in explicit `run_jobs.py`; no startup jobs or external scheduler installed.
- Searchable paginated reference controls, shared table/form/error/pagination components, permission-aware customer navigation, task client links/filter/composer, and CRM notification links.
- Full PostgreSQL suite: **27 passed, 0 skipped** in 437.99 seconds, including all migration/adoption/drift/startup tests and four M4 workflow tests. Separate M4 subset: 4 passed. Frontend: **7 passed**, lint clean, build passed.
- Real backend/frontend browser smoke: client/contact/installation/note creation, lead, opportunity, follow-up completion, pipeline stage change, lead conversion, archive/restore and mobile client navigation passed with no page errors. Evidence: `../../../work/v2-m4-browser-smoke.json`.
- Development public upgrade `0003 -> 0004` repeated in-memory comparisons of frozen V1 columns: all values and counts unchanged (3 users, 1 project, 6 categories, 12 tasks, 0 comments, 0 attachments). Evidence: `../../../work/v2-m4-db-preservation.json`.

### M5 — Support and documents implemented and validated

- Frozen additive `0005_support_documents`: ticket categories/SLA, sequence-generated ticket numbers, client-linked tickets, messages, protected per-client integration credentials, generic documents/categories. Legacy attachment metadata is backfilled without moving, renaming or deleting files/rows.
- Support All/My/Unassigned/Open/Waiting/Resolved/Closed queues, bounded search/filter/pagination, assignment/reassignment, validated statuses, public replies and private staff notes, SLA/resolution/first-response timestamps, activity and deduplicated notifications. Default roles preserve staff access; assignment and closing require their specific permissions.
- ClassGuru endpoints use high-entropy per-client bearer keys stored only as hashes, one-time issuance, rotation/revocation/expiry, disabled/archived client rejection, durable per-key limits, client-scoped access and retry idempotency across key rotation. Internal notes and private files are excluded from explicit external response schemas.
- One shared storage service handles task/client/project/company/support uploads, signature/type/size validation, safe random filenames, authenticated download and removal. Generic metadata includes tags, categories and notes. Client profiles include Support/Documents/Integrations. Task and project deletion retain recoverable file inventory.
- Legacy task attachment API remains available. `/uploads/<filename>` is now an authenticated compatibility route; anonymous links require an explicit consumer transition. See `docs/ATTACHMENT_TRANSITION.md`. Files are retained after routine removal; no automated purge is configured.
- ClassGuru contract and PHP 8 example: `docs/CLASSGURU_SUPPORT_INTEGRATION.md`, `examples/classguru_support.php`. PHP runtime is unavailable locally, so the sample was reviewed but not executed/linted with PHP; actual API authentication/idempotency/isolation paths passed PostgreSQL-backed tests.
- Development public `0004 -> 0005` upgrade passed on PostgreSQL 18.6. All original V1 counts and values preserved: 3 users, 1 project, 6 categories, 12 tasks, 0 comments, 0 attachments. Synthetic migration tests additionally retain a real legacy attachment file and verify both download routes. Evidence: `../../../work/v2-m5-db-preservation.json`.
- Final full backend suite: **34 passed, 0 skipped**, 583.32 seconds. Additional M5 subset: **7 passed**, 233.24 seconds. Includes fresh/head, populated V1 adoption, M4-to-head legacy attachment migration, seed/drift/startup checks, role denials, private-note isolation, key lifecycle, retry conflicts, cross-client file denial and retained file inventory. `alembic current`: `0005_support_documents`; `alembic check`: no new upgrade operations.
- Frontend: **9 passed**, lint clean, production build passed. Edge/Playwright with local Vite/Uvicorn passed ticket creation, reply/private note, status workflow, document upload/download/metadata/removal, client documents and activity on desktop/mobile; no page errors or horizontal overflow. Evidence: `../../../work/v2-m5-browser-smoke.json`.

## Remaining full scope

| Milestone | Exact pending work |
| --- | --- |
| M4 Clients/CRM | Implemented above. Integrate future module profile tabs in M5/M6; cross-module aggregate reporting/calendar in M8. |
| M5 Support/documents | Implemented and validated above. Extend document entity registry as M6/M7 resources are added. PHP runtime validation and deployment-side Apache upload access checks remain release/operator checks. |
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
- Prior commits: `a0d6ace`, `22378ed`, `a472ea6`, `19c7b4a`. Validated gate commit: `44417cd`. M4 commit: `0b6e75c`. Remote CI, release security audit and production deployment have not run.

## Resume commands and next work

1. Read AGENTS.md and this file; inspect `git status --short --branch` and `git log -10 --oneline` before touching unfinished work.
2. Keep the authorized test URL in process environment or local untracked configuration only. Set `WORKFORGE_TEST_AUTHORIZED_TARGET` to the exact disposable `hostname/database` for a remote database. Do not load production configuration.
3. From backend run `.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider`; from frontend run `npm test`, `npm run lint`, `npm run build`.
4. The existing development public schema is already at `0005_support_documents`; do **not** adopt/stamp V1 again. Future revisions use `alembic upgrade head` after review.
5. Current milestone: M5 Support/Documents validated. Next: **M6 Subscriptions/Finance**, then M7–M9. Remaining M2/M3 polish above is still required for release.

## Active work

M4's interrupted checkpoint was inspected, retained and committed as `0b6e75c`; the progress checkpoint is `95982d6`. M5 validation above is complete. M6 models/services/schemas/router/tests were prepared outside the repository while the final M5 suite ran; they are not yet a validated milestone. Continue subscriptions and finance automatically, preserving M5's frozen migration.
