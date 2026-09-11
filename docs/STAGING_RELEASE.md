# Staging validation, backup and rollback

This is a procedure for a separately authorized staging environment. It does not authorize production access or deployment. Keep the current production Neon database, live VPS and PostgreSQL service on port 5433 untouched. The release assessment and exact tested commit belong in [V2_FINAL_AUDIT.md](V2_FINAL_AUDIT.md).

## Prepare an isolated environment

1. Check out the recorded release commit. Provision a separate PostgreSQL 18 database, a separate upload directory, Python 3.13 and Node.js 24. Confirm the staging database's hostname/database independently before running any command; never infer safety from the variable's name.
2. Configure an untracked environment from `backend/.env.example`. Use a fresh high-entropy JWT signing key, staging-only database credentials and explicit staging frontend CORS origin. Set `BUSINESS_TIMEZONE`, `UPLOAD_DIR`, company details and currency deliberately. `VITE_API_URL` is public build configuration; never put secrets in frontend variables.
3. Install `backend/requirements-dev.txt` in a new virtual environment and run `npm ci` in `frontend/`. For the runtime use `requirements.txt`; development tools are not required by the API.
4. Restore a previously approved database/upload backup into the isolated staging targets if rehearsing existing-data adoption. Protect copied personal data with the same access restrictions as the source. Disable outbound integrations and schedules during restoration; the Guru GlobalHQ worker does not run on startup.

## Rehearse migrations

Run from `backend/`, with the staging environment already loaded:

```sh
alembic current
alembic heads
```

For an **unversioned V1 copy only**, run `python adopt_v1.py` in check mode, investigate every mismatch, then run `python adopt_v1.py --stamp` after validation passes. Do not manually stamp around drift. For a versioned copy, preserve its revision and upgrade normally. A fresh empty staging database needs no adoption.

```sh
alembic upgrade head
alembic current
alembic check
```

Expected sole head: **`0009_release_indexes`**. Its parent is `0008_company_settings`, whose parent is `0008_operations`; these form one linear chain despite the repeated numeric prefix. The M9 revision adds two indexes and changes no stored values. Do not rewrite applied migrations. Compare pre/post row counts, primary/foreign-key integrity and private in-memory value checks; record counts and pass/fail only. Preserve legacy filenames and document recovery inventory. Use `seed_admin.py` only for a fresh empty environment, never as an upgrade shortcut.

## Validate the deployed staging shape

1. Use another explicitly disposable database/schema for `WORKFORGE_TEST_DATABASE_URL`; run `python -m pytest` with zero database-backed skips. Run frontend `npm test`, `npm run lint`, `npm run build`. Inspect startup at head and clear rejection behind head.
2. Start `uvicorn app.main:app --host 127.0.0.1 --port 8000` from `backend/` under the staging service manager. Serve `frontend/dist` with SPA fallback through a staging Apache virtual host; proxy the staging API to loopback. Configure HTTPS and preserve Authorization headers. Do not expose Uvicorn directly.
3. Keep uploads outside the document root and deny direct Apache storage access, including old `/uploads` aliases. Follow [ATTACHMENT_TRANSITION.md](ATTACHMENT_TRANSITION.md). Check an old authenticated download, a new document, a forbidden HR/private article download, traversal rejection and upload limits. The API bounds the complete request to `MAX_UPLOAD_MB + 1` MiB and each file to `MAX_UPLOAD_MB`; set the proxy request limit consistently.
4. Smoke-test admin/manager/member login and same-session permission revocation, independent bulk tasks, projects/comments/files, client/lead conversion, external ticket retries/private notes, subscription renewals, issued invoices/partial and final payments/reversals, receipts, attendance/corrections/leave, knowledge/assets, search/calendar/reports/CSV, dashboard and settings. Verify mobile navigation and Light/Dark/System plus five accents. Inspect invoice Save-as-PDF on A4 and Letter.
5. Issue a staging client integration credential and run the PHP example with synthetic data; retry the same ticket request ID, test changed-payload conflict and revoke the key afterward. The ClassGuru source is separate; arrange its own integration review before connecting a real installation.
6. Run `python run_jobs.py --limit 25` only against the staging environment with synthetic due records. Confirm one completed run and an immediate repeat without duplicates; inspect run history. Follow [SCHEDULER.md](SCHEDULER.md) for a later single operator-managed schedule. No production cron is configured by this procedure.

## Backups and restoration

Before any later separately authorized release, pause application writers and the worker, then back up PostgreSQL and the complete uploads directory as one recovery point. Include document/legacy attachment rows and recovery inventory; a database-only backup cannot restore files. Preserve the source release commit, revision, configuration version and checksums separately from secrets. Encrypt and restrict backup access and apply the organization's retention policy.

Example **staging rehearsal only**, using preconfigured libpq service entries and a fresh, empty restore target:

```sh
pg_dump --format=custom --file=staging-before.dump "service=workforge_staging"
pg_restore --exit-on-error --no-owner --no-privileges --dbname="service=workforge_staging_restore" staging-before.dump
```

Use PostgreSQL 18-compatible client tools. Credentials belong in protected service/password configuration, never command history or source control. Copy the upload tree without renaming files, verify checksums, and point the restored application's `UPLOAD_DIR` at the copied tree. Recheck counts/constraints and representative authorized downloads before considering the backup usable.

## Rollback and release decision

Keep the previous app/build artifacts and the consistent database/upload recovery point. If validation fails, leave staging isolated and investigate; prefer a reviewed forward fix for additive migrations. Do not blindly run `alembic downgrade` or run old code against an unreviewed newer schema. When restoration is necessary, restore into another isolated target first, validate it with the matching application version, then follow an explicitly approved environment switch. Preserve intervening financial/history records for reconciliation; never silently erase post-backup business transactions.

Staging acceptance requires the checks above, operator confirmation of proxy/storage/backup behavior and business review of permissions, attendance and billing defaults. Passing local release checks means **ready to validate staging**, not permission to deploy production.

## Branding-only candidate

For the Guru GlobalHQ branding checkpoint after `f0e6150`, use the new recorded release commit with this same procedure and existing technical configuration. Rebuild the frontend and restart the backend through the normal approved process so public metadata/default labels are refreshed. No branding migration or data backfill is required; the head remains `0009_release_indexes`. Keep existing hostnames, environment variable names, service paths, browser persistence keys and ClassGuru integration identifiers. Verify login/sidebar/Settings/browser title, report filenames and the invoice product footer in staging. Configured company identities and historical invoice issuers are intentionally retained. Existing staging acceptance and later production authorization requirements still apply.
