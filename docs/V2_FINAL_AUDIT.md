# Guru GlobalHQ V2 Final Requirement Audit

Audit started 2026-09-10 from **`d7e070c`**, after M8's recovered **66 passed / 0 failed / 0 skipped** backend gate, 23 frontend tests, lint/build, desktop/mobile and PostgreSQL preservation checks. Final development head: **`0009_release_indexes`**. No production access or deployment.

Final assessment: **READY FOR STAGING**. PASS means an implemented, authorized, usable flow with schema/backend/frontend and relevant validation evidence. PARTIAL would identify remaining required work, MISSING an absent usable implementation, and BLOCKED an external prerequisite. Historical pending entries in V2_PROGRESS are superseded by this final evidence. This assessment authorizes no production action.

## Platform and work

| Requirement | Status | Actual implementation/evidence or remaining work |
| --- | --- | --- |
| Existing application retained | PASS | V1 models, IDs, JWT endpoints, single-task API and authenticated attachment routes remain; six-table value preservation and accumulated regressions pass. |
| Alembic baseline/adoption/future upgrades | PASS | Frozen baseline, check-before-stamp adoption, additive immutable revisions; fresh/V1/drift/startup tests. No active create_all fallback. |
| Automated backend/frontend/migration testing | PASS | PostgreSQL namespace fixtures, pytest, Vitest, lint/build and CI definitions. M8 gate has no skips. |
| Authentication/JWT/login/logout | PASS | V1 HS256 wire compatibility, required subject/expiry, bounded invalid-token handling and deactivation tests pass with PyJWT. Login/logout UI works; logout remains local token removal, not a server blacklist. |
| Dynamic RBAC/default mappings | PASS | Effective server permissions, custom roles, same-session revocation and V1 admin/manager/member restrictions pass, including legacy project/account/category routes. Final 75-test gate includes denial regressions. |
| Role editor and user assignments | PASS | Settings RoleSettings UI, protected APIs, live same-session grant/revocation tests and browser checks. Default compatibility mappings remain fixed. |
| Per-user preferences/themes | PASS | Light/Dark/System, Blue/Purple/Green/Orange/Rose, semantic tokens, early cached application, persistence and system change listener. Final all-theme browser matrix passed. |
| Structured reusable activity | PASS | Entity events and HR/private-knowledge filtering remain bounded; Profile uses actor-filtered stored events. Project create/edit/remove now emit activity; API/UI regressions pass. |
| Administrative audit | PASS | Login, roles, account/category mutations, archives, subscriptions, invoice/payment/reversal/settings/exports are audited. Regression tests verify actor/change metadata and exclude secrets. |
| Notification center/read/unread/entity links | PASS | Header unread count and center read actions reauthorize retained entity/document content. Revoked permissions and private HR/articles stay hidden from list/count/read-all; focused/full backend and frontend tests pass. |
| Task CRUD/comments/attachments | PASS | Existing routes retained, transaction services, ownership rules, activity and assignment/comment notifications; accumulated V1/task tests and browser flow. |
| Independent multi-task composer | PASS | Add/remove/duplicate independent cards, all fields and count-aware submit, atomic bulk endpoint and row-specific errors; backend rollback/frontend retention tests. |
| Bulk task actions | PASS | Status/assignee/priority/category changes are atomic with object and assignment permissions. Frontend controls use current permissions; batch rollback/denial regressions pass. |
| Checklist/order/progress | PASS | Bounded checklist, completion and ordering with task lock/activity. Whole-list replacement is explicit; checklist IDs are not external stable identities. |
| Task dependencies | PASS | Self/cycle rejection, unfinished blockers and completion validation serialized together; API/UI tests. |
| Task watchers | PASS | Follow/unfollow independent of assignee; comment notifications, unique association and task access. |
| Task tags | PASS | Normalized reusable tags, exact case-insensitive task filtering and saved-filter persistence/removal are implemented; backend, frontend and actual browser flows pass. |
| Recurring tasks | PASS | Daily/weekly/monthly/custom intervals; unique occurrences/locks, month-end anchoring, bounded central worker, invalid-rule isolation; no startup generation. |
| Task templates | PASS | Four shared seeds plus paginated search/create/edit/remove UI; owner/settings-manager authorization, optional project references, FK validation and independent task application pass. Removing templates preserves generated tasks. |
| List/filter/pagination | PASS | Task/board pages are bounded; growing project/user references use paginated searchable selectors. Comment/attachment pages are bounded to 100 with matching indexes and eager author loading. V1 optional-pagination array compatibility retained. |
| Kanban | PASS | Independently paginated status columns, drag/drop and accessible selects with server validation. |
| Saved filters | PASS | Per-user create/apply/remove UI and APIs include tag filters. Reusing a name atomically updates its filter; ownership, persistence and removal pass backend/browser checks. |
| Projects | PASS | Paginated searchable create/edit/list/delete UI with confirmation and retained errors; effective permissions plus legacy role restrictions; real search/activity deep links pass API/frontend/browser checks. |
| Shared task calendar | PASS | Permission-filtered month/week/day deadline projection, bounded date range and click navigation; backend/browser tests. |

## Customers and finance

| Requirement | Status | Actual implementation/evidence or remaining work |
| --- | --- | --- |
| First-class clients and friendly unique codes | PASS | Separate PK/sequence code, required business/contact/address/panel/status/account fields; search/filter/page/create/edit/archive; M4 tests/browser. |
| Multiple contacts | PASS | Contact rows, serialized primary flag and partial uniqueness; client Contacts UI. |
| Products/installations | PASS | Configurable products, domains/version/deployment/integration flags and notes, client Products UI. |
| Client profile integrations | PASS | Overview/contacts/products/tasks/support/subscriptions/invoices/payments/documents/notes/activity connected to existing relations. |
| Leads and pipeline | PASS | Eight stages, lead fields, configurable product reference and assigned salesperson; list/pipeline/details. |
| Opportunities | PASS | Separate records, stage/value/client/lead links, UI pipeline and detail; M4 regression coverage. |
| Follow-ups/history/reminders | PASS | Bounded follow-ups, completion/reschedule, lead activity, shared calendar and worker dedupe. |
| Convert lead to client | PASS | Transactional serialized repeat-safe conversion; original lead/history/opportunities linked and retained. |
| Support ticket lifecycle/queues | PASS | Ticket number/client/category/priority/status/assignee/source/SLA/resolution, All/My/Unassigned/Open/Waiting/Resolved/Closed, search/page and authorization. |
| Replies/internal staff notes | PASS | Separate explicit external serializers exclude internal notes; assignment/reply/close permissions, messages and history tests/browser. |
| Support attachments/activity/notifications | PASS | Shared protected storage, ticket timeline and deduplicated assignment/reply events. |
| ClassGuru external authentication | PASS | High-entropy per-client bearer credentials stored as hashes, expiry/revoke/rotate, archived/disabled rejection and database rate limits. No HMAC timestamp semantics claimed. |
| External retries/client isolation | PASS | Unique client/external_request_id plus payload digest, identical retry returns original and changed retry conflicts, including rotation; no private note/article leak. |
| Integration docs/PHP client | PASS | Complete API contract, safe PHP 8+ client, syntax and actual PHP 8.5.10 create/retry/read/reply/private-note-isolation checks pass. Temporary credential revoked. ClassGuru itself remains outside this repository. |
| Plans and subscriptions | PASS | Configurable product plans, Decimal agreement snapshots, start/expiry/cycle/grace/auto-renew/status fields and client links; API/UI and lifecycle tests. |
| Renewals/plan changes/history | PASS | Serialized/idempotent renewal, retained history, monthly anchor and immutable snapshots. Auto-renew flag records intent; worker does not charge or silently renew. |
| Upcoming/expired subscriptions/reminders | PASS | Derived expiry states, bounded lists, calendar/dashboard/reports and explicit worker reminders. |
| Invoices and invoice items | PASS | Decimal quantities/rates, consistent rounding/tax/discount, unique numbers, immutable issued client/issuer/pricing snapshot, draft editor failure retention. |
| Payments/partial/final balances | PASS | Authoritative posted records; currency/client checks, locks prevent concurrent overpay, unique request/reference behavior and simultaneous retry tests. |
| Reversals and finance history | PASS | Retained original payment and separate reversal with actor/reason; balance/status restored; no silent historical rewrite/deletion. |
| Invoice lifecycle/overdue/cancellation | PASS | Derived paid/partial/overdue states; zero totals; safe cancellation/reversal rules and audit. |
| Printable/exportable invoices | PASS | Browser Print/Save PDF (not server PDF); all fields and 45 lines verified visually/textually on A4/Letter. M8 issuer text and final M9 A4/Letter content/all-page visual checks passed. |
| Expenses/categories/receipts | PASS | Configurable categories, Decimal cost/currency, cancellation retains history, shared secure documents; M6 tests/browser. |
| Finance permission/isolation | PASS | Internal domain RBAC plus cross-client relationship checks; no client-facing finance API; dedicated tests for invalid links and sensitive operations. |

## Team, resources and operations

| Requirement | Status | Actual implementation/evidence or remaining work |
| --- | --- | --- |
| Optional employee profiles | PASS | Separate authentication identity, unique code/optional user, HR fields, manager/status/skills, archival and history protection; private contact/notes policy. |
| Internal attendance | PASS | Employee self-service, business timezone, one daily/open session, check-in/out duration and clean invalid/concurrent state errors. No student/biometric coupling. |
| Attendance correction/review | PASS | Requested/original values retained, approver validation/audit and notifications, approval/rejection permissions. |
| Attendance calendar/month summaries | PASS | Bounded history, business date summaries/calendar and reports with self/manager scope. |
| Configurable leave types/requests | PASS | Full-day inclusive ranges, eligibility, serialized overlap protection, retained statuses/reviewer/note/history. |
| Leave approvals/cancellation/calendar | PASS | Review authorization, notifications/activity/audit and approved calendar projection; tests/browser. No payroll balances claimed. |
| Generic shared documents | PASS | One storage service/entity authorization, metadata/tags/categories, file signature/type/size limits, path protection and authenticated download/remove. |
| Legacy task attachment transition | PASS | Rows/filenames/files retained and tested from M4/V1 migration; authenticated compatibility URLs, recovery inventory after task/project deletion. Apache staging access checks remain required. |
| Document management | PASS | Company/client/project/employee/knowledge/asset/invoice/expense/support targets, logical categories/tags and metadata, paginated UI. |
| Knowledge base | PASS | Categories/draft/published content/tags/search/author/dates; private fetch/search/activity/document isolation tested. Plain text rendered safely. |
| Support knowledge links | PASS | Multiple protected links/unlinks/navigation; external support serializers exclude internal articles. |
| Assets/register | PASS | Configurable categories, unique code, client/employee assignment history, Decimal cost, status/renewal/notes and shared documents. |
| Global search | PASS | Ten indexed, bounded permission-filtered groups; privacy/revocation tests and actual project search-click navigation pass. HR/private article/document content remains filtered. |
| Shared calendar | PASS | Seven module families, bounded ranges/page, date/timezone semantics and entity navigation; private leave scope tested. |
| Reports/analytics | PASS | Nine SQL aggregate modules, task trends/workload, support timing/groups, clients/products, CRM, subscription currency values, finance/expenses, attendance/leave; focused and full tests/browser. |
| CSV export | PASS | Same report permissions/bounds, exact decimals, formula escaping, audit; content/privacy regressions. |
| Business dashboard | PASS | Bounded role-relevant aggregates, private feed rules and independent widget failure recovery; server/UI/browser tests. |
| Centralized Settings | PASS | Company/general/users/roles/module catalogs/attendance/leave/appearance/reminders/integrations/security, typed allowlist excludes stored secrets. |
| Durable job runner | PASS | One explicit CLI, run history, transaction advisory lock, bounded due batches, durable dedupe receipts, rollback safety and permission-aware recipients. |
| Cross-module links | PASS | Existing client/support/employee/subscription/invoice/asset relations reused; M7/M8 browser workflows. Project link correction tracked above. |
| Responsive UI/navigation/errors | PASS | All 23 major screens passed at 1440px and 390px, no page errors or horizontal overflow. Light/Dark/System, all five accents, persistence, mobile navigation and affected task/account form/error flows passed. |
| Security/dependency audit | PASS | Patched Python/JWT and npm dependency stack reports zero known vulnerabilities. Authentication, IDOR/revocation, integration/private-note, uploads, finance and shared-surface regressions pass; see SECURITY_REVIEW.md. |
| Database/performance audit | PASS | One linear head; fresh/V1/M6/M7/M8 upgrade paths, no-op seeds, startup safety and drift pass. Existing 59-table values/PK/FK retained. Growing lists use bounded queries; invoice payments are batch-aggregated and comment authors eagerly loaded. |
| Release/setup/backup/rollback documentation | PASS | README and module docs finalized; STAGING_RELEASE.md covers isolated restore/adoption/upgrade, Apache/private storage, test/smoke, scheduler, consistent database/upload backups and safe rollback/reconciliation. No deployment executed. |

## Repository inspection findings

All backend router modules are registered in main.py. No production debug bypass or active SQLite path was found. `create_all` occurs only in frozen fresh-baseline construction and synthetic V1 test fixtures; it is not startup schema management. Placeholder input attributes, disabled controls and test mocks are legitimate uses, not missing features. The former `/projects/{id}` search/activity destination now resolves to the Projects screen with an ID filter. Profile displays structured actor-filtered events. The final scan verified all 19 router modules are registered; the remaining TODO matches are the legitimate task status `todo`. No unfinished stub, active SQLite path, debug-only endpoint or startup schema fallback was found. Browser navigation and API workflows resolved across all major modules. Historical hosting files remain explicitly historical.

## Final release gate

| Check | Result |
| --- | --- |
| Full backend | **75 passed, 0 failed, 0 skipped**, 1695.70 seconds; all database tests used the authorized disposable PostgreSQL target. |
| Warnings | Two upstream test-library deprecations: Starlette's httpx compatibility adapter and AnyIO BlockingPortal alias. They do not affect application behavior; neither is hidden. |
| Full frontend | **28 passed** across 15 files; clean lint and successful production build (1913 modules, 481.36 kB JS / 138.46 kB gzip). |
| PostgreSQL | **18.6**, current = sole head **0009_release_indexes**, clean Alembic drift, models match head. |
| Migration paths | Fresh -> head; populated V1 validator/adoption -> head; M6 -> M7 -> head; M8 -> M9; legacy attachments, seed no-op and head/behind startup checks pass in the accumulated suite. |
| Existing values | Public M8 -> M9 retained original values in all **59 pre-existing tables**; read-only PK/FK and row-count recheck passed. V1 counts remain users 3, projects 1, categories 6, tasks 12, comments 0, attachments 0. Synthetic migration tests cover nonempty comments/files. |
| Browser | 23 screens × desktop/mobile; all theme modes/accents; project editing/search, template -> bulk tasks, comment failed-save retention, attachment byte round trip, tag/saved filters, account create/edit/deactivate/reactivate and existing-token denial pass. |
| Invoice output | Browser Print/Save PDF, three pages each on A4 and Letter, all 45 lines and totals checked by extraction and all six pages visually reviewed. |
| PHP | Official PHP 8.5.10 CLI with verified download checksum; syntax and local integration create/retry/read/reply/private-note isolation passed; credential revoked. |
| Dependencies | Python and npm advisory scans: **zero known vulnerabilities**; dependency files unchanged since those scans. |
| Repository | `git diff --check` and tracked/new-file credential scan passed; no development connection, API/signing secret, access token or tracked .env. |

Local evidence lives outside Git under `../../../work/`: `v2-m9-full-pytest.log`, `v2-m9-final-frontend-*.log`, `v2-m9-browser.json`, `v2-m9-details-browser.json`, `v2-m9-php.json`, `v2-m9-print-inspection.json`, `v2-m9-db-preservation.json`, `v2-m9-final-integrity.json`, `v2-m9-final-drift.log` and `v2-m9-repository-audit.json`. The review records only synthetic browser data and safe counts/booleans, never copied production content or credentials.

## Scope limits and staging acceptance

No required item remains PARTIAL, MISSING or BLOCKED. Operational defaults are explicit: one daily attendance session; full-day leave without payroll/balance accrual; plain-text internal articles; prefix global search; bounded calendar/report ranges; currencies kept separate without conversion; in-app notifications only; manual subscription renewal and payment recording; one invoice per payment; browser-generated PDF; no payment gateway, outbound messaging or ClassGuru-source changes. These match the agreed initial V2 scope rather than placeholders.

Local validation does not verify the live VPS, real Apache rules, production backup restoration or a real ClassGuru installation. Those are staging acceptance actions, not development credentials to request or production experiments to perform. The recommended next step is the exact isolated procedure in [STAGING_RELEASE.md](STAGING_RELEASE.md): provision separate database/uploads/secrets, restore an approved copy, validate/adopt only if unversioned, upgrade to the sole head, run tests and proxy/storage/role/finance/integration/job smoke checks, verify backup restoration, then obtain a separate deployment decision. **Do not deploy production from this task.**

## Public branding follow-up — 2026-09-12

The branding-only checkpoint following validated candidate **`f0e6150`** changes the public name to **Guru GlobalHQ**. The M9 scope classification remains **72 PASS, 0 PARTIAL, 0 MISSING, 0 BLOCKED**. Its full 75-test backend result above remains the baseline; this follow-up ran four affected PostgreSQL regressions (all passed, zero skips), all 30 frontend tests, lint/build and desktop/mobile branding smoke. It did not claim a new full backend run.

The public copy, metadata, CSV filenames and print footer passed verification. A4/Letter print content and branding layout passed. Current and sole head remain `0009_release_indexes`, drift is clean and migration files are unchanged. Stable technical identifiers and financial issuer history are intentionally preserved. See [BRANDING_RENAME.md](BRANDING_RENAME.md) for the complete remaining-occurrence list and validation details.

The existing **READY FOR STAGING** assessment remains valid. Use the commit containing this follow-up as the candidate for the existing staging acceptance procedure; production was not deployed.
