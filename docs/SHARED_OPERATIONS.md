# Shared operations

## Search

`GET /search?q=prefix` searches permitted Tasks, Projects, Clients, Leads, Support Tickets, Users, Employees, Invoices, Knowledge Articles and Documents. Results include names/titles and navigation links, never private HR fields, message content or article bodies.

Search is case-insensitive prefix matching, requires 2–100 characters and escapes wildcard characters. Matching `lower(column)` indexes use PostgreSQL `text_pattern_ops`. The default is five results per resource, maximum 25; use `resource`, `offset` (maximum 1000) and `has_more` for further pages. There is no unrestricted full-text scan or expensive global total count. Narrow a large result set by prefix.

Document results obey the linked entity's permission and privacy rules, regardless of uploader. Draft/archived knowledge is visible only to its author or knowledge managers. Employee directory results contain names/codes, not personal contacts or HR notes. `/directory/users/{id}` exposes only an active user's public directory identity and an employee link when permitted.

## Calendar

`GET /calendar?start=YYYY-MM-DD&end=YYYY-MM-DD` returns events in an inclusive range of up to 93 days. Results are paginated, default 100 and maximum 200 per page. Optional repeated `kind` values select task, crm, support, subscription, invoice, leave or asset events.

The UI provides month/week/day views, filters and links. It displays pending task deadlines, pending CRM follow-ups, unresolved support SLAs, active/trial subscription expiry dates, outstanding issued invoices, approved leave and non-retired asset renewals. Each module requires its corresponding view permission. Employees see their own approved leave; leave managers may see team leave. No leave reason or internal ticket note is exposed.

Dates use `BUSINESS_TIMEZONE`. Date-only events begin at business midnight; their ending instant is exclusive. `/operations/context` supplies the business timezone/date. The UI paginates busy periods and exposes filters instead of fetching all event pages automatically.

## Reports and business dashboard

`GET /reports` lists available modules. `GET /reports/{module}?start=YYYY-MM-DD&end=YYYY-MM-DD` requires `reports.view` plus the underlying module's view permission. Modules: tasks, support, clients, crm, subscriptions, finance, expenses, attendance and leave. Inclusive date ranges are limited to 366 days. Summary values and grouped tables are calculated in SQL; breakdowns are capped at 100 groups (daily series at 366) and report truncation explicitly.

The Reports screen provides dates, module selection, summary cards/tables, loading/empty/error states and CSV download. `format=csv` applies identical permissions/limits and records an export audit event. CSV contains report metadata and section/row/field/value columns, preserves decimal strings and escapes spreadsheet formula prefixes. It does not export raw private records.

Each report distinguishes current snapshots from period activity. Invoice totals use issued snapshots; paid totals exclude reversed payments; balances are current even when a historical period is selected. INR, USD and other currencies remain separate rows. CRM lead/opportunity estimates remain separate, using the existing INR convention. Attendance does not infer absence on unrecorded days; leave usage clips inclusive calendar days to the range. Completion trends use recorded task activity, not `updated_at`; pre-event V1 completions have no reconstructed trend.

`GET /dashboard/business` is additive; the V1 `/dashboard/` contract remains available. Widgets use SQL aggregates and eight-item task/activity projections. Finance/customer/team widgets require their domain permissions; team availability requires management access. Private activity uses the existing entity filters. Database failures within a widget group return a safe group error while other groups remain usable, with retry controls; raw exceptions and query parameters are never sent to the browser.

## Settings, scheduling and linked records

Settings uses typed company/reminder configuration and existing module catalogs. Custom-role editing and user assignments preserve compatibility roles. See [SETTINGS.md](SETTINGS.md) and [SCHEDULER.md](SCHEDULER.md) for permissions, issuer snapshots, live permission refresh, durable run history and the single scheduled entry point.

Employee profiles link attendance, leave, assigned tasks and authorized documents. Subscription profiles include their bounded invoice list; invoices link back to their client/subscription and show payments. Assets link their renewal calendar. Existing client, CRM and support sections use original relationships and paginated APIs; no duplicate display records are created.

## Migrations

`0008_operations` adds search/calendar query indexes and durable operational run/receipt tables. `0008_company_settings` adds a nullable historical issuer snapshot and report indexes. Both preserve existing row values. See `V2_PROGRESS.md` for actual validation state. No scheduler is configured in production by this development effort.
