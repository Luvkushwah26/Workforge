# Guru GlobalHQ V2 Progress

Updated: 2026-09-10. **V2 is incomplete. This is an isolated development checkpoint, not deployable release approval.**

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
| M6 Subscription/finance | Implemented and validated in the checkpoint below. Cross-module reports/calendar follow in M8. |
| M7 Team/resources | Implemented and validated in the checkpoint below. Shared calendar/report integration follows in M8. |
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
4. The existing development public schema is already at `0008_company_settings`; do **not** adopt/stamp V1 again or edit applied historical migrations. Future revisions use `alembic upgrade head` after review.
5. Completed milestone: **M8 Shared Operations**. Active milestone: **M9 Release Readiness**. Historical checkpoint notes below describe their state at the time; the final M8 gate supersedes their pending validation items.

## M6 — validated checkpoint

Previous milestone commit: **`ed05409`**, M5 Support/Documents. M4 is `0b6e75c`; its progress checkpoint is `95982d6`. The interrupted M6 changes were inspected and retained. The M6 milestone commit contains this validation entry; use `git log` to identify it.

M6 is implemented and **fully validated against the authorized development PostgreSQL database**:

- Plans, subscription snapshots/lifecycle, renewal history/idempotency/month-end anchor; explicit renewal/grace/auto-renew semantics.
- Decimal invoices/items, immutable issued values, payments, partial/final balances, request/reference deduplication, row-lock serialization, append-only payment reversals and audit history. No external payment gateway.
- Expense categories/records/cancellation, shared invoice/expense documents, client finance tabs, invoice editor/print, payments and subscription screens, plan/category settings.
- `BUSINESS_TIMEZONE` defaults to Asia/Kolkata; `tzdata==2025.2` supports Windows. Financial floats are rejected at input. Monetary JSON remains strings. Linked-account deletion now returns a safe conflict instead of a database error.
- Authorized public development upgrade **`0005_support_documents -> 0006_finance` passed**. In-memory before/after comparison preserved all values in **38 existing tables**, including document recovery inventory. PK checks passed and FK orphans were zero. V1 counts remain users 3, projects 1, categories 6, tasks 12, comments 0, attachments 0. Re-running upgrade at head did not duplicate nine expense categories. Evidence: `../../../work/v2-m6-db-preservation.json`.
- Focused M6 PostgreSQL suite: **9 passed, 0 skipped**, 405.92 seconds. Includes simultaneous competing payments, simultaneous retries, duplicate reference across invoices, reversal retention, client-link isolation, plan-price/invoice snapshot preservation, rounding and month-end renewal behavior.
- Frontend rerun: **11 passed**, lint clean, production build passed. The invoice editor regression verifies retained input and decimal-string payloads; account deletion errors retain the directory and display a conflict. `docs/FINANCE_OPERATIONS.md` documents exact accounting, lifecycle and retry rules.
- Desktop/mobile browser smoke passed subscription/renewal, invoice issuing, partial/final payment, reversal, expense/receipt/cancellation and client finance tabs, with no page errors or mobile overflow. Invoice print is browser Print / Save PDF, not server generation. The original paid invoice and a 45-line invoice on both A4 and Letter were checked by PDF text extraction and visual inspection of all pages: client/address/email, invoice number/dates, every line/quantity/rate, subtotal/discount/tax/total, paid/status/outstanding and final notes are present and readable. Evidence: `../../../work/v2-m6-browser-smoke.json`, `../../../work/v2-m6-print-inspection.json`.
- Final accumulated backend suite: **43 passed, 0 failed, 0 skipped**, 927.58 seconds, including the final Unicode reference regression. Redacted output: `../../../work/v2-m6-final-pytest.log`. `alembic current` confirms `0006_finance (head)`; `alembic check` reports no new upgrade operations. Fixes address V1's integer `is_active` in reminder queries, zero paid-balance formatting and case-folded reference expansion; regression assertions were retained.
- Additional final browser/API checks passed trial/active/suspended/cancelled/expired subscription states, grace/history, rejected Unicode reference retaining form input and zero paid balance, partially paid overdue status, explicit reversal/cancellation retaining original payments/items, and mobile cancellation display. No page errors. Evidence: `../../../work/v2-m6-final-browser.json`.
- The preceding recovered full run also passed 43 tests in 860.71 seconds. The final run reports 290 deprecation warnings from existing Pydantic class-config, Starlette/AnyIO alias and python-jose `utcnow` use; dependency cleanup remains M9 work. No database test was skipped or weakened.

### Pre-commit validation gate

| Check | Actual result |
| --- | --- |
| Revision / migration | `0006_finance`; `0006_finance_add_subscriptions_and_internal_finance.py` |
| Backend | 43 passed, 0 failed, 0 skipped; 927.58 seconds |
| Frontend | 11 passed; lint and production build passed |
| Browser / PDF | Desktop/mobile workflows passed; single-page and 45-line A4/Letter PDF content and all-page visual inspection passed |
| Preservation | All original values in 38 pre-M6 tables unchanged; V1 counts unchanged; PK/FK checks passed |
| Migration | M5-to-M6 public upgrade, fresh-to-head, populated V1 adoption-to-head, startup safety, seed no-op and drift checks passed |
| Financial regressions | Decimal rounding, immutable snapshots, concurrent overpayment/retry/reference protection, retained reversals, restored balance/status, month-end anchor, authorization and failed form retention passed |

Next exact step: continue M7 with employee profiles separate from users, attendance/corrections, leave workflow, knowledge articles/support links and assets using shared documents. M6 requires no further schema reset, adoption or reimplementation. No production action occurred.

## M7 validated checkpoint — team and resources

Previous validated commit: **`6a3d5b6`** (M6). This M7 checkpoint follows it. Current public development revision: **`0007_team_resources`**. Do not reset or re-adopt it. No production connection or modification occurred.

- Employee profiles, attendance/check-in/out/current state, correction review, leave workflow/types, knowledge articles/ticket links and assets are implemented using existing RBAC, events and shared documents. HR notes are HR-only; contact details and employee documents are self/HR. Private knowledge and HR activity are filtered at shared endpoints. Unlinking a knowledge reference also requires article access.
- Additive migration `0007_team_resources_add_internal_team_attendance_leave_.py` adds ten tables, two display-code sequences and leave/knowledge/asset catalogs. Public development M6 -> M7 passed: **all original values in 47 pre-existing tables preserved**, PK/FK checks passed; V1 counts remain users 3, projects 1, categories 6, tasks 12, comments 0, attachments 0. Repeated head upgrade kept seed counts 5/7/9 unchanged. Evidence: `../../../work/v2-m7-db-preservation.json`. Applied migration is now immutable.
- Initial focused backend run: **9 passed**, 0 failed/skipped, 291.31 seconds; 114 pre-existing dependency deprecation warnings. Expanded `test_team_resources.py` now has 12 tests. Final accumulated suite: **55 passed, 0 failed, 0 skipped**, 1248.15 seconds, including the final unlink-authorization and label-lookup regressions. The earlier complete pass was 55/55 in 1042.83 seconds. Final run emitted 433 dependency deprecation warnings (Pydantic class Config, Starlette AnyIO alias, python-jose utcnow); no failing database checks. One earlier full attempt stopped after its first test because the extra log-file pipeline reported insufficient disk space. It was restarted without that pipeline; no repository/data cleanup was performed.
- Frontend Employees, Attendance, Leave, Knowledge Base and Assets pages, Settings catalogs/policy, shared document targets, ticket linking and sidebar are connected. **15 frontend tests passed** (including four M7 interactions); final lint and production build passed after the permission controls and readable category/type labels were completed.
- Desktop browser flow has passed employee create/edit/profile/upload, member check-in/out/correction/leave submission, manager review, HR download denial, draft knowledge invisibility/publication/ticket linking, asset assignment/edit/upload/download. Mobile smoke also passed, including employee/asset edits, leave request/approval, published knowledge search, navigation and permission-aware settings. No page errors or horizontal overflow. The browser harness initially waited for a hidden desktop sidebar link during mobile login; that harness check was corrected, and the remaining/affected cases passed. Browser uses a separate owned synthetic schema; original development rows remain untouched.
- Post-migration read-only checks passed across all **57 tables** on PostgreSQL **18.6**: PK/FK integrity and all pre-M7 counts remained unchanged. `alembic check` reported no new upgrade operations. Evidence: `../../../work/v2-m7-final-integrity.json`, `../../../work/v2-m7-browser-smoke.json`.
- Operational semantics/privacy are documented in `docs/TEAM_RESOURCES.md`.

### M7 final validation gate

| Check | Actual result |
| --- | --- |
| Revision | `0007_team_resources` (head) |
| Backend | 55 passed, 0 failed, 0 skipped; 1248.15 seconds |
| Frontend | 15 passed; lint and production build passed |
| Browser | Desktop/mobile workflows and final affected cases passed; no page errors/overflow |
| Migration | M6 -> M7, fresh -> head, populated V1 adoption -> head, startup current/outdated, seed no-op and drift passed |
| Preservation | All original values in 47 pre-M7 tables retained; final PK/FK checks across 57 tables passed; V1 counts unchanged; legacy attachment/file recovery tests passed |
| Security/concurrency | HR contacts/documents/activity isolation, unpublished knowledge isolation including external API and unlink denial, approval permissions, locked simultaneous check-ins/leave, asset assignment history passed |

M7 limitations are explicit operational defaults: full-day leave without payroll/balance entitlements; one attendance session per business day with reviewed corrections; plain-text internal articles. No external services or production changes were required. Existing dependency deprecations and PHP runtime/deployment-side checks remain M9/operator items.

Exact next step after committing this checkpoint: M8 permission-filtered calendar/search, aggregate reports/CSV, business dashboard, centralized settings and one durable operational-job entry point. Continue sequentially into M9 release audit; do not reimplement M1–M7.


## Active M8 work

M7 committed cleanly as **`2d2c40b`**. Current development revision is **`0008_operations`**. M7's complete gate passed: 55 backend / 15 frontend tests, lint/build, desktop/mobile, migration/preservation/drift. No M7 reimplementation is needed.

M8 implementation proceeds in stable submodules: (1) indexed, permission-filtered search/calendar, (2) SQL aggregate reports/CSV and dashboard, (3) centralized settings and durable unified jobs, (4) cross-module UI and final migration/regression/browser checkpoint. Full suites run at milestone boundaries; focused tests during implementation.

Defaults: global search uses escaped case-insensitive prefixes (minimum two characters) and bounded results, backed by matching indexes; calendar ranges are capped and paginated. Financial aggregates remain decimal strings grouped by currency. Attendance/leave aggregates retain self-versus-manager rules; HR notes and private knowledge are never search content. One explicit job runner handles recurring tasks and due reminders using transactional locking, durable run records and deduplication, never app startup. All work remains development-only.


### M8 submodule checkpoint: search and calendar

- Bounded prefix search with matching PostgreSQL indexes across all ten required resource groups; safe directory detail and direct navigation. Shared documents and unpublished knowledge use the existing entity visibility rules; private HR/contact/note content is excluded.
- Shared month/week/day calendar, module filters, event navigation and pagination across tasks, CRM, support, subscriptions, invoices, approved leave and assets. Business-day boundaries and self/manager leave access are enforced server-side.
- Focused backend: **3 passed**, 0 failed/skipped, 134.44 seconds. Includes private document ownership denial, permission revocation, index operator classes, event pagination and timezone boundaries. Frontend: **4 new focused tests passed**; lint/build passed; search/calendar desktop/mobile smoke passed with no page errors/overflow. M7's prior full 55-test checkpoint remains the baseline; the expanded full suite is reserved for M8 completion.
- Development public M7 -> `0008_operations` upgrade passed. All original values in **57 pre-existing tables** preserved, PK/FK checks passed, V1 counts unchanged, repeat upgrade no-op. Evidence: `../../../work/v2-m8-db-preservation.json`, `../../../work/v2-m8-search-calendar-browser.json`. Applied migration is immutable.
- Durable job-run and due-event receipt tables are established for the upcoming worker; dispatch and job observability are still pending. Reports/CSV, business dashboard, centralized settings, remaining cross-module links and the final M8 validation gate remain required.

Next exact step: implement SQL aggregate reports and permission-filtered CSV/dashboard, then centralized settings and the unified operational worker. A later additive migration may be needed for company invoice snapshots/query indexes; do not modify applied `0008_operations`.

### M8 submodule checkpoint: reports and business dashboard

Search/calendar checkpoint is **`ecb5afb`**. Read-only `alembic current` confirms **`0008_operations (head)`**; `alembic check` passed with no new upgrade operations. The explicit M6 -> M7 preservation/no-op regression also passed (1 test, 79.84 seconds).

- Nine SQL report modules now cover tasks, support, clients, CRM, subscriptions, finance, expenses, attendance and leave. UI has bounded date filters, cards/tables, empty/loading/error states and audited CSV export. Decimal strings and currency separation are retained; current balance versus date-period semantics are explicit. Private HR fields and unauthorized client names are excluded.
- Additive business-dashboard API and responsive screen replace the task-only landing experience while preserving `/dashboard/`. Role-aware widgets use aggregates, small task/activity projections and existing privacy rules. Per-group database failures roll back to a savepoint and return a safe widget error; other groups continue rendering.
- Focused report/permission backend tests: **2 passed**, 0 failed/skipped, 104.33 seconds. After the client-name restriction, its focused security regression passed again (1 test, 86.13 seconds). The partial-dashboard failure regression passed (1 test, 81.47 seconds). Covered exact balances/reversals/currencies, date boundaries, clipped leave, completion events, CSV formula injection/auditing, permission revocation and safe error isolation.
- **2 focused frontend tests passed** after final UI changes; lint clean and build passed. Desktop/mobile browser smoke and final affected rerun passed all nine report modules, CSV content and dashboard widgets/navigation without page errors or horizontal overflow. Evidence: `../../../work/v2-m8-reports-browser.json`; redacted focused logs remain outside Git.
- No new schema change in this submodule; the 57-table preservation evidence remains applicable. Full accumulated suites and the final M8 migration/browser gate are still pending; these focused passes do not declare M8 complete.

Next exact work: centralized typed company/reminder settings and role editing, unified durable jobs, cross-module links, then the full M8 gate. Initial uncommitted typed settings files may accompany this checkpoint; inspect Git status before continuing. No production action occurred.

### Active final M8 validation

Reports/dashboard committed as **`3844136`**. Current uncommitted work adds centralized settings, custom-role editing/assignment UI with live permission refresh, company issuer snapshots, the unified worker/run history and employee/subscription/invoice/calendar links.

- Public development migration **`0008_operations -> 0008_company_settings` passed**: all original values in **59 pre-existing tables** retained, PK/FK checks passed, V1 counts still 3 users / 1 project / 6 categories / 12 tasks / 0 comments / 0 attachments. No-op seed counts passed. Evidence: `../../../work/v2-m8-settings-db-preservation.json`. Both applied M8 revisions are immutable. `alembic check` passed with no new operations.
- Focused settings/jobs backend: **4 passed**, 0 failed/skipped, 216.51 seconds. Additional invalid-recurrence isolation regression: **1 passed**, 90.66 seconds. Covers current-permission recipients, once-per-due-event receipts, bounded backlog progress, competing runners, persisted failure with rolled-back work, issued issuer-history retention and same-JWT custom-role revocation.
- Focused frontend: **5 passed** across company/role editing, search/calendar interaction and retained invoice input. Lint/build passed before the last cross-link/default refinements; complete frontend checks are now running.
- Actual worker smoke in the owned synthetic browser schema: first run completed with 3 events / 4 notifications; immediate repeat completed with 0 events / 0 notifications. Public development domain rows were not processed by this worker.
- Full accumulated backend suite is running, redacted output `../../../work/v2-m8-full-pytest.log`. Full frontend/lint/build logs use `v2-m8-full-*`; Settings/jobs browser checks are running. Do not claim final M8 complete until these results and final browser/preservation checks are recorded.

Submodule checkpoint update: complete frontend gate passed **23 tests**, clean lint and production build. Settings/jobs, live role grant/revocation with the same JWT, employee-task/subscription-invoice links, issuer display, and desktop/mobile smoke passed. Final search/calendar smoke passed once after integration changes. The explicit worker ran only in the owned synthetic browser schema. Final read-only PostgreSQL **18.6** integrity check passed across **59 tables** with pre-upgrade counts unchanged. `git diff --check` and a scan of all 246 tracked/new source files passed; no local connection/signing secret, Neon credential pattern or tracked `.env` was found. Applied migrations were not edited. This stable settings/worker submodule is checkpointed while the full accumulated backend gate continues; M8 is not yet declared complete.

Next exact step: inspect the running full gate and browser results, fix genuine failures with focused regressions, finish the M8 validation record/commit, then begin the M9 requirement audit. Scheduler/settings semantics are documented in `SCHEDULER.md` and `SETTINGS.md`. No production schedule, database access or deployment occurred.

## M8 COMPLETE — recovered final gate, 2026-09-10

Committed implementation checkpoints: **`ecb5afb`** search/calendar, **`3844136`** reports/dashboard, **`b32365f`** settings/worker/cross-module links. The interrupted backend process completed; its complete redacted summary was recovered rather than rerunning the suite unnecessarily.

| Check | Final evidence |
| --- | --- |
| Backend | **66 passed, 0 failed, 0 skipped**, 1892.58 seconds; `../../../work/v2-m8-full-pytest.log` |
| Warnings | 489 dependency deprecations: Pydantic class Config, Starlette/AnyIO alias, python-jose UTC clock. Review during M9; no hidden test failures. |
| Frontend | **23 passed** in 14 files; lint and production build passed. No application changes after this gate. |
| Browser | Desktop/mobile search, calendar, all nine reports/CSV, dashboard partial recovery, settings, worker notifications, live role grants/revocation and cross-module links passed. |
| Database | PostgreSQL 18.6; `alembic current` and sole `heads` result **`0008_company_settings`**. Final `alembic check`: no new upgrade operations. |
| Migration paths | Full suite passed fresh -> head, populated V1 validation/adoption -> head, legacy attachment retention, M6 -> M7 -> head, startup at head/outdated rejection and seed no-op checks. |
| Preservation | M7 -> operations retained all original values in 57 tables; operations -> settings retained all original values in 59 tables. Final read-only recheck: PK/FK integrity across 59 tables passed, original counts unchanged. V1 counts: 3/1/6/12/0/0 for users/projects/categories/tasks/comments/attachments. |

`alembic history --verbose` and the actual revision declarations confirm this single chain:
`0001_v1` (parent None) -> `0002_platform` -> `0003_task_v2` -> `0004_customers_crm` -> `0005_support_documents` -> `0006_finance` -> `0007_team_resources` -> `0008_operations` -> `0008_company_settings`.
Each arrow is the next revision's `down_revision`. The two filenames starting with `0008_` do not form separate branches. Neither applied file was renamed or rewritten.

Final preservation recheck log: `../../../work/v2-m8-final-integrity-recheck.log`; drift: `../../../work/v2-m8-final-drift.log`. The first reconnection was denied by the new session's network sandbox; after granting development-only network access, all read-only checks passed. No data reset, production connection, production job, push or deployment occurred.

Known limits remain documented: in-app channels only; prefix search; bounded calendar/report ranges; currency separation without exchange conversion; one explicit scheduler command requiring later operator configuration. PHP runtime verification, final dependency/security audit, legacy UI polish and complete release documentation belong to M9.

**Next exact step: M9 requirement-by-requirement audit in `docs/V2_FINAL_AUDIT.md`, then fix confirmed gaps and run the final release gate.** Preserve all M1–M8 checkpoints.

## Active M9 release gate — 2026-09-10

M8 is committed as **`d7e070c`**. M9 is intentional uncommitted progress; do not reset it. The full requirement map is in `V2_FINAL_AUDIT.md`.

- Implemented read-time notification privacy after permission revocation, private HR/article/document filtering, a live header unread badge, real Profile activity, working project deep links, and effective permissions/audit on legacy project/account/category mutations.
- Added task-template create/edit/remove UI and ownership validation, reusable optional-project rows, exact tag filters and saved-filter removal/upsert, paginated searchable task references, bounded comment/attachment pages, author eager loading, task error retention and assignment controls. Authentication account deactivation preserves history and immediately denies existing tokens; self-deactivation/demotion is protected.
- Replaced legacy JOSE with PyJWT while testing the V1 HS256 wire format. Updated FastAPI/Starlette/multipart and frontend Router/Vite/Vitest dependencies. Python and npm advisory audits now report **zero known vulnerabilities**. Added bounded JWT claims/password validation and declared/streamed request-body size enforcement. Pydantic class-config deprecations are removed.
- Authorized public development database upgraded **`0008_company_settings -> 0009_release_indexes`**. The new revision adds comment/attachment query indexes only. All original column values in **59 tables** preserved; V1 counts **3/1/6/12/0/0** unchanged; PK/FK and repeated-upgrade no-op checks passed. Evidence: `../../../work/v2-m9-db-preservation.json` and `v2-m9-upgrade.log`. Applied historical revisions remain untouched.
- Focused regressions passed: **14 backend tests** across release/task/auth checks, then the expanded release file passed eight checks and exposed a synthetic migration fixture missing required V1 task fields. Corrected fixture; the isolated M8 -> M9 preservation/index test passed (**1 passed**, 56.27 seconds). Request-body limit regression also passed. Latest focused frontend run: **8 passed** in three files. Earlier complete frontend run: 26 passed; final expanded suite is pending.
- Full final backend gate is now running: `../../../work/v2-m9-full-pytest.log`. Final frontend/lint/build, all-screen desktop/mobile/theme validation, PHP runtime validation, read-only drift/integrity and staging documentation are still pending. Do not claim final M9 complete from focused passes.

Resume by recovering that full-test log and `v2-m9-browser.log`; fix only genuine failures, finish the audit/docs and final gate, then commit. Current database head is **`0009_release_indexes`**. Local browser validation uses a separately owned synthetic schema, never the copied V1 rows. No production access, deployment or scheduler configuration has occurred.

## M9 COMPLETE — release validation, 2026-09-10

The accumulated backend process completed successfully and its final result was recovered. No duplicate full backend run was started. All M9 implementation changes are covered by the following final gate; earlier pending entries above are historical.

| Check | Final result |
| --- | --- |
| Full backend | **75 passed, 0 failed, 0 skipped**, 1695.70 seconds. Authorized PostgreSQL only; `../../../work/v2-m9-full-pytest.log`. |
| Warnings | **2 upstream test-library deprecations**: Starlette httpx adapter and AnyIO BlockingPortal alias. No suppressed warnings or application failures. |
| Full frontend | **28 passed** in 15 files, 6.45 seconds; clean lint; production build passed (1913 modules, 481.36 kB JS, 138.46 kB gzip). Last code changes were Team search race/empty state and TaskDetail reset/accessibility; this gate followed them. |
| Browser | All **23 screens at desktop/mobile** passed; no page errors/overflow. Light/Dark/System, OS theme switching, all five accents and persistence passed. Project edit/search links and template -> independent bulk tasks passed. Final task/comment retry retention, attachment byte round trip, tag/saved-filter removal, account create/edit/deactivate/reactivate and same-token 401/200 behavior passed. Test-selector ambiguity was corrected without changing application behavior or weakening assertions. |
| PDF | Existing synthetic 45-line invoice printed with final frontend to A4 and Letter, three pages each. Client/dates/all lines/quantities/rates/totals/status/balance verified in text; all six rendered pages visually inspected. Browser Print/Save PDF, not server PDF. |
| PHP | PHP 8.5.10 syntax and real local API create/retry/read/reply/private-note isolation passed. Removed deprecated no-op curl_close; temporary credential revoked. |
| Database | PostgreSQL **18.6**, current/sole head **0009_release_indexes**, clean `alembic check`, all 59 tables pass read-only PK/FK checks. Original values preserved on M8 -> M9 and V1 counts unchanged at **3/1/6/12/0/0**. |
| Migration tests | Full suite covers fresh -> head, populated V1 check/adopt -> head, M6 -> M7 -> head, M8 -> M9 indexes/data retention, seed no-op, legacy files and startup head/behind safety. No applied historical migration rewritten. |
| Dependencies | Python and locked npm advisory scans report **zero known vulnerabilities**. Dependency files unchanged since clean scans. |
| Repository | All **19 routers registered**; final markers/routes/performance review complete. `git diff --check` and all tracked/new-file secret scan passed; no dev URL/key/token or tracked .env. |
| Requirement audit | **72 PASS, 0 PARTIAL, 0 MISSING, 0 BLOCKED** in `V2_FINAL_AUDIT.md`. Agreed operational limits are documented, not omitted features. |

README, migration, task, integration, finance, team, scheduler, security and staging/backup/rollback guides are finalized. M1–M8 commits remain intact, with M8 final checkpoint **`d7e070c`**. The M9 release commit immediately following this record contains the complete validated changes; resolve its exact hash with `git log -1 --oneline` rather than embedding a self-referential hash.

**Release assessment: READY FOR STAGING.** Next work is the isolated staging acceptance procedure in `docs/STAGING_RELEASE.md`: separate database/uploads/secrets, restored-copy validation/adoption where required, upgrade/head/drift checks, tests, Apache/private-upload checks, synthetic role/finance/ClassGuru/job smoke and backup restoration. No development milestone remains incomplete. Live production/VPS deployment and production database migration remain unauthorized and were not performed.

## Public branding checkpoint — 2026-09-12

Validated M9 release candidate **`f0e6150`** is the parent of this branding-only checkpoint. The public product name is **Guru GlobalHQ**. No M1–M9 functionality was reimplemented. The commit containing this record is the new release candidate; resolve its exact hash with `git log -1 --oneline` after committing.

- Inventory: all 257 original tracked files, including hidden configuration, inspected before edits; 114 case-insensitive matches on 104 lines classified. The final source inventory and every intentionally retained occurrence are in `BRANDING_RENAME.md`.
- Updated login/sidebar/search/Settings/directory copy, browser title/application metadata, API documentation title, report download names, new unconfigured company default, operator/example messages and current product documentation. Invoice output labels the issuer separately and adds a product footer. Existing issuer snapshots/fallback, configured company data, APIs, auth/session keys, domains, environment variables and deployment paths remain intact.
- Affected PostgreSQL backend tests: **4 passed, 0 failed, 0 skipped**, 125.32 seconds. Coverage includes branding/defaults, unchanged service contract, configured issuer retention, login, report authorization and immutable invoice snapshots. Two existing upstream test-library deprecations remain (Starlette httpx adapter and AnyIO BlockingPortal alias). Initial network-denied setup did not reach the database; the authorized rerun passed.
- Full frontend: **30 passed** in 16 files (`npm test -- --maxWorkers=2`), clean lint and successful production build. The initial unconstrained run had four five-second test timeouts; bounding worker concurrency passed without changing assertions or application behavior.
- Localhost desktop **1440px** and mobile **390px**: actual login, browser title/meta, dashboard, sidebar, Settings and mobile navigation passed; no page errors or horizontal overflow. Existing token/preferences keys continue working.
- Browser Print/Save PDF: A4 and Letter retain all 45 synthetic line items, quantities/rates, client/dates/totals/status/balance across three pages. New document title/footer verified; first/final pages visually checked for branding/layout. No server PDF generator or financial-record mutation was introduced.
- Read-only development verification: current = sole head **`0009_release_indexes`**, `alembic check` clean, startup guard passed. Every migration file is byte-for-byte unchanged; no new migration, public-data update or database reset. Tests used isolated schemas and browser checks used the existing owned synthetic schema.
- Dependency manifests/locks are unchanged from the clean M9 advisory scans. `git diff --check` and tracked/new-file secret scan passed. Evidence logs remain outside the repository under `../../../work/branding-*`.

Branding is complete and ready for the existing release procedure, with the same staging acceptance requirements as M9. Follow `STAGING_RELEASE.md`; no production access, deployment, push, domain change or scheduler configuration was performed. No branding blocker remains.
