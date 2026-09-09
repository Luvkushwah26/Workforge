# Shared operations

## Search

`GET /search?q=prefix` searches permitted Tasks, Projects, Clients, Leads, Support Tickets, Users, Employees, Invoices, Knowledge Articles and Documents. Results include names/titles and navigation links, never private HR fields, message content or article bodies.

Search is case-insensitive prefix matching, requires 2–100 characters and escapes wildcard characters. Matching `lower(column)` indexes use PostgreSQL `text_pattern_ops`. The default is five results per resource, maximum 25; use `resource`, `offset` (maximum 1000) and `has_more` for further pages. There is no unrestricted full-text scan or expensive global total count. Narrow a large result set by prefix.

Document results obey the linked entity's permission and privacy rules, regardless of uploader. Draft/archived knowledge is visible only to its author or knowledge managers. Employee directory results contain names/codes, not personal contacts or HR notes. `/directory/users/{id}` exposes only an active user's public directory identity and an employee link when permitted.

## Calendar

`GET /calendar?start=YYYY-MM-DD&end=YYYY-MM-DD` returns events in an inclusive range of up to 93 days. Results are paginated, default 100 and maximum 200 per page. Optional repeated `kind` values select task, crm, support, subscription, invoice, leave or asset events.

The UI provides month/week/day views, filters and links. It displays pending task deadlines, pending CRM follow-ups, unresolved support SLAs, active/trial subscription expiry dates, outstanding issued invoices, approved leave and non-retired asset renewals. Each module requires its corresponding view permission. Employees see their own approved leave; leave managers may see team leave. No leave reason or internal ticket note is exposed.

Dates use `BUSINESS_TIMEZONE`. Date-only events begin at business midnight; their ending instant is exclusive. `/operations/context` supplies the business timezone/date. The UI paginates busy periods and exposes filters instead of fetching all event pages automatically.

## Migration and remaining M8 integration

`0008_operations` adds search/calendar query indexes and durable operational run/receipt tables. It preserves all existing row values. Run history and due-event dispatch, aggregate reports/CSV, the business dashboard and centralized configuration are the next M8 submodules; see `V2_PROGRESS.md` for their actual implementation state. No scheduler is configured in production by this development effort.
