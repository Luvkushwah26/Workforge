# Team and resources

M7 adds optional employee profiles, company attendance, leave, internal knowledge and assets. It does not connect to ClassGuru student attendance or biometric systems. Upgrade the existing database with `alembic upgrade head`; revision `0007_team_resources` adds tables and catalogs without rewriting V1–M6 data. Historical migrations remain immutable.

## Employees and privacy

Employee codes (`EMP-0001`) are unique sequence-generated display identifiers. A profile may have no login; a login may have no profile. Each login can link to at most one employee. Once linked, that identity cannot be reassigned or removed through profile editing, preserving attendance and approval attribution.

`employees.view` permits the internal directory. Private notes require `employees.manage`; phone/email and employee documents are limited to the employee and HR administrators. Attendance/leave management permission alone does not grant HR document access. Directory fields include employment dates, department, designation, skills and status. Shared document lists, downloads and activity apply the same privacy boundaries.

End employment with inactive/terminated status and an end date. Close or correct open attendance first. Employment date edits cannot exclude recorded attendance. No employee hard-delete API is provided; referenced authentication accounts are protected from deletion by the existing conflict response.

Login accounts can separately be edited/deactivated under Settings → Users. Deactivation preserves employee/financial/activity history and denies existing bearer sessions on their next API request. Reactivation restores account access; it does not change employment status. An administrator cannot deactivate or demote their own account. Notifications and shared activity retain the same private employee/document checks after permission changes.

## Attendance

`/attendance/current` gives authoritative button state and any open session. Check-in/out requests lock the employee row. PostgreSQL additionally enforces one entry per employee/business date and one open session. Repeated or simultaneous check-ins return a clean conflict. Checkout must follow check-in and cannot exceed 36 hours; use a correction for an invalid or forgotten session.

Timestamps are timezone-aware UTC instants. Attendance dates and lateness use `BUSINESS_TIMEZONE` (default `Asia/Kolkata`). Settings → Attendance Policy configures weekdays, start time, grace minutes and optional late detection. Monthly summaries show recorded time, approved leave and missing past workdays using current policy. They do not calculate payroll, holiday entitlements or leave balances. Date/time input controls explicitly use the browser's local timezone and submit aware timestamps.

Corrections contain the requested date/times/status, reason, requester and review. Another authorized attendance manager must approve or reject; self-review is denied. Approval validates employment dates, future times, duration and overlap, retains the previous attendance snapshot, writes audit/activity and notifies the employee. Reviewed requests cannot be silently rewritten. Employees see their own corrections; attendance managers can review the team.

## Leave

Leave types are configurable and can be deactivated. Requests cover 1–366 inclusive calendar days. Pending and approved requests cannot overlap for the same employee, including concurrent submissions. Rejected/cancelled requests retain history and allow replacement requests.

Another leave manager reviews requests and provides a note. Approval rechecks employment eligibility. Employees can cancel pending requests and future approved leave; a manager must cancel approved leave that has started. Reviews and cancellation retain attribution, activity and notifications. Approved dates feed the attendance and shared calendars; self/manager visibility remains enforced. Employee profiles link their attendance, leave, assigned tasks and authorized documents.

## Knowledge and support

Articles contain plain text, categories, tags and draft/published/archived status. Content is rendered as text, never executable HTML. Knowledge managers may maintain articles; other readers see published articles and their own authored records. Lists, direct fetches, documents, ticket links and shared activity respect visibility after publication changes.

Support staff with the relevant permissions may link published articles and remove visible links. Unlinking retains the article and ticket activity. ClassGuru integration responses never include internal knowledge content or links. The external credential does not authorize internal article/document endpoints.

## Assets and documents

Assets have unique sequence-generated codes (`AS-00001`), configurable categories, provider/reference, optional employee/client assignment, renewal dates and exact decimal cost/currency. New assignments require valid active employees and non-archived clients. Activity records retain previous/new assignments; audit records retain complete before/after values. Retire assets through status changes with confirmation; no hard-delete API destroys history.

Employee, knowledge and asset documents use the existing shared storage service, type/size checks and authenticated routes. Uploaders cannot bypass the referenced entity's permissions. Existing task attachment records, filenames, files and recovery records are unchanged.

## Default permissions and validation

Admins manage profiles and all modules. Managers manage attendance, leave, knowledge and assets, but have directory-only employee access. Members use their own attendance/leave and read published knowledge. Custom roles use the existing RBAC system.

Run `python -m pytest tests/test_team_resources.py -v` with the authorized disposable PostgreSQL configuration, then the full backend suite and frontend `npm test`, `npm run lint`, `npm run build`. Tests cover real transaction concurrency, privacy/direct-ID denials, external knowledge isolation, legacy financial preservation and fresh/adopted migrations. Never use production for these checks.
