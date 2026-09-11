# Guru GlobalHQ Repository Instructions

## Product

Guru GlobalHQ is a live internal business-management application that is being expanded from a task-management system into a broader internal operations platform.

Do not rename the product unless explicitly instructed.

## Current stack

Backend:

- Python 3.13
- FastAPI
- SQLAlchemy
- Pydantic
- PostgreSQL
- JWT authentication

Frontend:

- React
- Vite
- JavaScript
- Tailwind CSS v4
- React Router
- Axios

Current architectural pattern:

- backend/app/models
- backend/app/schemas
- backend/app/routers
- backend/app/auth
- backend/app/utils
- frontend/src/pages
- frontend/src/components
- frontend/src/services
- frontend/src/context
- frontend/src/layouts
- frontend/src/hooks
- frontend/src/utils

Prefer extending these patterns rather than replacing the architecture.

## Current production environment

The repository README contains historical Render/Vercel deployment documentation. Do NOT treat that as the current production infrastructure.

Current production is:

Frontend:
https://workforge.classguru.co.in
React/Vite static build hosted on the user's Linux VPS using aaPanel + Apache.

Backend:
https://workforge-api.classguru.co.in
FastAPI hosted on the same VPS using aaPanel + Apache reverse proxy.

Production database:
Neon PostgreSQL 18.6.

Uploads:
Stored on the VPS.

A local PostgreSQL 18 server has also been installed on the VPS on port 5433, but it is NOT currently the production database.

Do not migrate production from Neon to local PostgreSQL as part of V2 unless explicitly instructed.

## Production safety

This application is already live and contains real data.

NEVER:

- connect tests or migrations to the production Neon database
- delete production data
- drop existing production tables
- destructively alter existing columns without explicit approval
- change production .env values
- commit secrets
- commit database passwords
- commit JWT secrets
- commit API keys
- commit production database dumps
- deploy changes to the live VPS
- push directly into the production deployment
- run seed scripts against production
- rewrite the project from scratch

Development must use a separate PostgreSQL development/staging database.

If a safe development DATABASE_URL has not been supplied, do not use the production URL. Ask for a development database before running schema-changing commands.

## Git workflow

Use a V2 development branch/worktree rather than altering the production state directly.

Preferred branch:
dev-v2

Keep changes in logical commits.

Do not deploy or merge into production unless explicitly asked.

Maintain:
docs/V2_IMPLEMENTATION_PLAN.md
docs/V2_PROGRESS.md

Update V2_PROGRESS.md as major work is completed so another Codex session can continue reliably.

## Backward compatibility

Existing V1 functionality must continue working unless a change is explicitly intended.

Existing features include:

- JWT login/logout
- admin / manager / member roles
- dashboard
- users
- projects
- categories
- task CRUD
- task priority/status/deadlines
- task search/filtering
- comments
- attachments
- profile page

Do not casually change existing API response shapes or URLs.

Prefer additive APIs and schema changes.

## Database migrations

Introduce Alembic before significant V2 schema work.

The existing production schema already exists and contains data.

Create a safe Alembic baseline for the existing schema. Do not attempt to recreate existing production tables.

Any new V2 schema changes must be represented by Alembic migrations.

Migrations should:

- preserve existing records
- use foreign keys and indexes appropriately
- be additive wherever possible
- have sensible downgrade behavior where practical
- be tested against a disposable PostgreSQL database

Do not rely on Base.metadata.create_all() as the long-term migration mechanism.

## Backend conventions

Follow the existing resource pattern:
model -> schema -> router -> service/helper where needed -> register router in main.py.

Keep endpoints thin when business logic becomes substantial.

Use database transactions for multi-record business operations.

Validate inputs with Pydantic.

Enforce authorization server-side.

Never rely only on frontend role checks.

Avoid N+1 query patterns.

Add pagination to potentially large resources.

Use UTC timestamps in storage where practical and consistently format them for the frontend.

## Frontend conventions

Reuse and improve existing components rather than building every screen independently.

Maintain a coherent design system.

Requirements:

- responsive desktop/mobile UI
- accessible controls
- consistent forms/tables/modals
- loading states
- empty states
- error states
- confirmation for destructive actions
- usable keyboard navigation where practical
- no hardcoded theme colors when semantic theme tokens can be used

Do not introduce a large UI framework unless there is a strong technical reason.

## Testing

Before considering a milestone complete:

- backend tests must run
- migration checks must run
- frontend build must succeed
- lint/type/style checks that exist in the repository must run
- critical API flows must receive tests
- existing functionality must not regress

Add a reasonable automated testing foundation where one does not exist.

At minimum cover:

- authentication
- permissions
- task creation/editing
- bulk task creation
- client CRUD
- support ticket creation
- subscriptions
- critical migration behavior

## Secrets and configuration

Never hardcode:

- database credentials
- API keys
- ClassGuru integration secrets
- SMTP credentials
- WhatsApp credentials

Add new settings to .env.example with safe placeholder values.

## ClassGuru support integration

The ClassGuru codebase is a different application and is not part of this repository unless explicitly supplied.

Implement the Guru GlobalHQ-side support integration API and documentation/sample PHP integration here.

Do not pretend to modify ClassGuru source files that are not present.

External support requests must use authentication such as a per-client integration key or signed request mechanism.

Do not expose unauthenticated ticket-creation endpoints to arbitrary callers.

## Scope

This is Guru GlobalHQ V2.

The complete target scope includes:

- advanced task management
- clients
- CRM
- support/helpdesk
- subscriptions
- billing
- payments
- expenses
- employees
- attendance
- leave
- notifications
- activity history
- audit logs
- RBAC
- themes
- calendar
- Kanban
- global search
- documents
- knowledge base
- asset management
- reports
- dashboard improvements
- application settings
- UI/UX improvements

Foundational dependencies may determine implementation order, but do not treat the foundation as the full scope.

Continue implementing the complete V2 specification unless blocked by a genuinely product-critical ambiguity or a production-data risk.
