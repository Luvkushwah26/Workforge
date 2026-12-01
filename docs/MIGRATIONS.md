# Database migrations

Run commands from `backend/` with Python 3.13 dependencies installed. Use a separately provisioned PostgreSQL development database. Never run tests or experimental revisions against production Neon or the VPS PostgreSQL instance on port 5433.

## Fresh development database

Configure development-only DATABASE_URL and SECRET_KEY in an untracked `.env`. Run `alembic upgrade head`, then `python seed_admin.py`. Start the API with `uvicorn app.main:app --reload`. Startup checks the revision and does not create tables. Default category data is seeded by migrations, not every startup.

## Existing V1 database

Back up PostgreSQL and the uploads directory together; verify restoration in a separate database first. Pause writers during adoption/upgrade. Use a restored disposable copy for rehearsal, never production for experimentation.

1. `python adopt_v1.py` validates tables, columns, types, nullability, indexes, unique constraints, foreign keys, primary keys and enum labels against the frozen V1 snapshot.
2. Investigate any mismatch. Do not bypass the verifier with a manual stamp. The actual production schema has not been inspected by this development task.
3. `python adopt_v1.py --stamp` repeats validation and writes only Alembic's version marker at `0001_v1`. It does not recreate application tables.
4. `alembic upgrade head` applies reviewed additive V2 revisions.
5. `alembic current` and `alembic check` verify revision and metadata alignment; then run application smoke checks.

An already-versioned database must use normal upgrades; the adoption command refuses to restamp it. The baseline refuses destructive downgrade. Restore a tested backup for rollback when a forward fix is unsuitable. Preserve existing attachment files and original relative upload paths.

## Future upgrades

The current M8 development chain is `0007_team_resources -> 0008_operations -> 0008_company_settings`. The first M8 revision adds operational run/receipt tables and query indexes; the second adds report indexes and a nullable invoice issuer snapshot. Null snapshots intentionally retain the historical issuer on existing invoices. Do not edit either applied revision or stamp over an unexpected revision. Normal `alembic upgrade head` preserves the existing tables and all original column values.

M9 appends **`0009_release_indexes`**, parent `0008_company_settings`, adding `(task_id, created_at, id)` on comments and `(task_id, id)` on attachments. It has no data backfill or destructive table operation. This is the sole current head. The public development upgrade retained all original values in 59 tables, with unchanged V1 counts and passing PK/FK checks. [STAGING_RELEASE.md](STAGING_RELEASE.md) gives the isolated backup/restore and versioned-upgrade rehearsal.

The development upgrade was checked by comparing primary keys and in-memory fingerprints of every original column before/after, plus row counts and foreign-key sanity. Only counts/booleans are recorded as evidence; do not put copied client/user/task content in migration logs. Keep attachments, storage recovery inventory and files together throughout backup/rehearsal.

Create revisions with `alembic revision --autogenerate -m "Describe change"` against development only. Review generated SQL, enum handling, data backfills, constraints and downgrade behavior; do not silently accept DROP operations. Keep historical revisions immutable and independent of evolving app models. Test fresh upgrades, populated upgrades, and `alembic check` before release.

## Test database

Set `WORKFORGE_TEST_DATABASE_URL` to an explicitly disposable PostgreSQL database. Loopback databases named `workforge_test*` are accepted. For an authorized remote development branch, also set `WORKFORGE_TEST_AUTHORIZED_TARGET` to its exact `hostname/database` (no password). This is a deliberate safety acknowledgement, never authorization to use production. Tests override application database settings before imports. The fixture creates a unique test schema and drops only that schema on teardown. It sets `SET LOCAL search_path` at every transaction boundary to support transaction poolers without touching the public schema. Run `python -m pytest` from `backend/`.

Migration workflow follows [Alembic's programmatic connection guidance](https://alembic.sqlalchemy.org/en/latest/cookbook.html#sharing-a-connection-across-one-or-more-programmatic-migration-commands).
