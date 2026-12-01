# Settings and permissions

Settings groups appearance, notifications, general/company configuration, users, roles, task catalogs, clients/CRM, support, subscriptions, expenses, attendance/leave, resources, integrations and security/jobs. Sections follow effective permissions; every mutation is also checked by the backend.

`GET/PUT /settings/company` and `/settings/reminders` require `settings.manage`. Requests use allowlisted Pydantic fields with unknown fields rejected. Settings responses do not enumerate arbitrary stored settings and cannot return credentials, password hashes, environment values or integration secrets. Changes record the setting key and changed field names in the audit log. Company details and reminder policy use the existing `application_settings` table.

Company name, legal name, address, email, phone, website, tax identifier and default currency are configurable. New invoice/expense/plan interfaces use the company currency default while retaining explicit per-record currency. CRM estimates retain their historical INR convention; changing the default does not convert existing records. New and edited draft invoices copy issuer details, finalized when issued. Later settings changes cannot rewrite issued invoice details or amounts. Migration `0008_company_settings` leaves existing invoices' issuer snapshot null, preserving their previous WorkForge representation.

Support categories/SLA hours, products, plans, expense/document/knowledge/asset categories, leave types and attendance policy use their existing typed catalog APIs. Lifecycle statuses retain tested business transitions. The business timezone is operator-managed through `BUSINESS_TIMEZONE`; review attendance/date implications before changing it. Authentication and storage secrets remain in environment configuration, outside normal settings APIs.

## Roles

Compatibility roles admin/manager/member remain fixed and continue to supply V1 permissions. Additional custom roles can be created/edited through the Roles & Permissions screen. User assignment adds or removes these roles; it never replaces the authentication user or HR profile. Removing an additional grant cannot remove a permission still granted by a compatibility role or another assignment.

`POST /roles`, `PUT /roles/{id}`, and `GET/PUT /users/{id}/roles` require `settings.manage`. System-role edits are rejected. User assignment is serialized on the user record; role changes retain audit entries. The same JWT immediately receives newly calculated permissions on the next API call. React refreshes effective permissions after local role edits, window focus, visibility restoration and every minute while visible; this cache is only for presentation, never server authorization.

## Integrations and operations

Manage per-client credentials from the client's Integrations section. Issuance/rotation shows a new secret once; existing secrets cannot be fetched. Revocation and archival rules remain enforced by the ClassGuru API. See [CLASSGURU_SUPPORT_INTEGRATION.md](CLASSGURU_SUPPORT_INTEGRATION.md).

Settings exposes sanitized system information and paginated job results, not a web-accessible command executor. Follow [SCHEDULER.md](SCHEDULER.md) for one controlled scheduled invocation; this repository does not configure or deploy production infrastructure.
