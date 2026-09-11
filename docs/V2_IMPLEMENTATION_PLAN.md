# Guru GlobalHQ V2 Implementation Plan

## Baseline and boundaries

Source: existing clean Git checkout at `D:/Programming/WorkForge`, revision `825004c`; isolated development branch `dev-v2`. Preserve V1 routes, response shapes, JWT identity, role enum, task IDs, and attachment files. `AGENTS.md` is authoritative. No production deployment, database connection, schema experiment, or Neon-to-VPS migration is authorized.

Production: Python 3.13/FastAPI and React/Vite on Linux VPS, aaPanel/Apache; Neon PostgreSQL 18.6; local VPS uploads. PostgreSQL on VPS port 5433 is not production. Historical Render/Vercel documentation is obsolete.

## Inspection findings

- Six existing tables: users, projects, categories, tasks, comments, attachments. PostgreSQL native enums: userrole, taskstatus, taskpriority. No Alembic or tests. Both app startup and seed_admin use create_all.
- Task routers enforce creator/assignee/privileged mutation rules; project/category/user mutations have stricter legacy roles. Preserve these restrictions while adding permission dependencies.
- Task collections and lookup endpoints are unpaginated. Add bounded paginated APIs while preserving legacy array contracts.
- Attachment rows reference tasks and random local filenames. Authenticated downloads exist, but the public `/uploads` mount bypasses authorization. Preserve stored paths and legacy download API; remove public bypass with documented compatibility impact.
- React pages use reusable Field/Button/Modal, Axios services, AuthContext, and Tailwind semantic tokens. Extend these; no UI framework replacement.

## Milestones and requirement map

| Milestone | Database / backend | Frontend | Validation and dependencies |
| --- | --- | --- | --- |
| M1 Migration and test safety | Frozen V1 Alembic baseline; guarded adoption command; startup schema check; explicit seeding; pytest fixtures using disposable PostgreSQL | Vitest/Testing Library; retain build/Oxlint | Fresh migration, populated V1 adoption, drift rejection, V1 auth/task regression. Prerequisite for schema work. |
| M2 Shared foundations | roles, permissions, role_permissions, user_roles; activity_logs and audit_logs; notifications with deduplication; user_preferences; shared pagination and transaction helpers | Permissions context, notification center, Light/Dark/System + five accents, accessible modal, grouped responsive navigation | Legacy role mapping, deny checks, preferences isolation, notification ownership and dedupe. Depends M1. |
| M3 Task V2 | Additive transactional `/tasks/bulk`; validated bulk actions; checklist, dependencies, watchers, tags, recurring rules/occurrences, templates, saved filters; task events/assignment and comment notifications | Multi-task composer with independent duplicate/remove rows and row errors; list pagination/multiselect; Kanban; advanced task detail | Batch rollback, per-row FK errors, permissions, cycle prevention, recurrence idempotency/concurrency. Depends M2. |
| M4 Clients and CRM | clients with unique sequence-generated display code, contacts, product catalog/installations, leads/opportunities, followups; transactional conversion preserving lead link/history | Client searchable list/profile tabs; contacts/products; lead pipeline and followups | Archive safety, contacts, conversion idempotency, assignment and due reminders. Depends M2. |
| M5 Support and documents | tickets, messages/internal notes, integration credentials with hashed secrets, request idempotency; generic document records retaining old task attachments | Support queues/detail/replies/assignment; documents/categories and uploads | Per-client authentication, cross-client denial, hidden internal notes, bounded upload validation, legacy attachment preservation. Depends M4. PHP example and integration docs included. |
| M6 Subscriptions and finance | plans, subscriptions/history, renewals; invoices/items and payments with Decimal/Numeric totals; expenses/categories; immutable payment ledger and locked accounting writes | Subscription expiry lists/history; invoice editor/print, payments and expenses/receipts | Discount/tax/rounding, outstanding balances, overpayment/status rules, renewal history and deduplicated reminders. Depends M4/M5. |
| M7 Team and resources | employee profiles separate from User; attendance/check-in/out/corrections approval; leave types/requests; knowledge articles; assets | Employee profiles, attendance calendar/month summaries, leave workflow, knowledge editor, asset register | Self-vs-manager access, duplicate check-in, checkout ordering, review permissions, overlapping leave, document permissions. Depends M2/M5. |
| M8 Cross-module operations | Bounded permission-filtered search/calendar; aggregate reports and safe CSV; settings; durable due-event worker for recurrence/notifications | Calendar month/week/day linking entities; global search; reports; role-relevant business dashboard/activity; centralized settings | Aggregates/bounds, permission leakage, CSV injection, job deduplication, navigation and mobile smoke tests. Depends M3–M7. |
| M9 Release readiness | Migration drift/upgrade rehearsal, production-neutral examples and backup/restore instructions | Full frontend checks and critical browser flows | Entire test suite, migration smoke and autogenerate drift, build/lint; review all requirements and record limitations. No deployment. |

## Implementation decisions

- Use explicit resource models, schemas, routers and services in existing directories. Cross-resource transactions commit only after validation and event creation succeed.
- Add numbered, immutable migrations; never import evolving application metadata into historical migrations. Existing V1 databases are validated then stamped, never recreated. Baseline downgrade refuses destructive teardown.
- User.role remains the compatibility default role; additional role assignments add explicit permissions. Object-level legacy restrictions remain unless a separately granted manage permission authorizes broader access.
- Currency uses decimal strings at API boundaries and Numeric in PostgreSQL. Default currency INR, configurable company details; no external payment gateway. Invoice status and balances are derived from posted payments and dates.
- Client/archive, employee employment state and document visibility are distinct from authentication account status. Human-readable codes use unique sequence-backed values, not row counts.
- Calendar and due jobs use UTC instants; company timezone defaults Asia/Kolkata. Attendance dates follow configured company timezone. Monthly recurrence clamps to the last valid day.
- Recurrence/reminders run through an explicit scheduled CLI worker, never application startup; use locks and unique occurrence/deduplication keys.
- Generic attachments are additive: retain V1 attachment records/files and authenticated routes, introduce reusable document metadata for other entities with explicit access checks. Never expose storage paths or integration hashes in API serializers.
- Paginate new resources (default 25, maximum 100), validate search length and constrain calendar ranges. Aggregate in SQL rather than downloading all rows.
- Server-side authorization controls all APIs, search results, events and exports. Frontend navigation follows effective permissions; user preferences remain self-service.

## Test and release strategy

Tests must use a disposable development PostgreSQL database explicitly identified as test-only. Never load production `.env` in test configuration. Validate schema migrations from empty and populated V1 databases, including preservation of IDs/relationships and attachment metadata. Add focused API tests per milestone and critical frontend interaction tests. Record exact commands, results, commit and pending work in V2_PROGRESS.md; unfinished scope remains pending, never relabeled complete.
