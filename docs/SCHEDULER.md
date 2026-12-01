# Operational scheduler

WorkForge uses one explicit entry point, run from `backend/` in the intended environment:

```sh
.venv/bin/python run_jobs.py --limit 25
```

On Windows, use `.venv\Scripts\python.exe run_jobs.py --limit 25`. `DATABASE_URL`, `SECRET_KEY`, upload settings and `BUSINESS_TIMEZONE` must identify that environment. Never load production configuration for a development rehearsal. Startup checks the Alembic head; it does not execute jobs. This development effort has not configured any production schedule.

## Scheduling later

After a separately approved staging rehearsal, an operator may configure one aaPanel/cron command every five minutes. Example paths are illustrative:

```cron
*/5 * * * * cd /srv/workforge/backend && .venv/bin/python run_jobs.py --limit 25 >> /var/log/workforge-jobs.log 2>&1
```

Run under the application service account with environment-file permissions restricted to that account. Arrange log rotation and alert on nonzero exit or an absence of successful runs. Do not put connection strings or secrets in crontab. Do not execute the example against production during development.

## Processing and bounds

- Due families: explicit CRM follow-ups, lead follow-up dates, support SLA approaching/overdue, subscription expiring/expired, invoice due/overdue, and asset renewal approaching.
- `--limit` is 1–100 records **per due family**, default 25. Already-receipted events are excluded before limiting, so batches advance through a backlog. Query statements have a 60-second timeout. Notification recipients are inserted in batches; audiences above 1,000 fail explicitly for operator review rather than silently dropping recipients.
- Recurrence uses the existing engine: at most 100 rules and one occurrence per due rule in a run. Repeated runs catch up; no unbounded startup generation. Invalid references or revoked creation/assignment access pause a rule; validation failures cannot undo unrelated reminders. Task activity records paused rules without sensitive error text.
- Business dates use `BUSINESS_TIMEZONE`; timestamps remain aware UTC. Subscription grace does not change the expiry reminder date. Cancelled/suspended subscriptions, settled/cancelled invoices, resolved tickets and retired/lost assets are excluded as applicable. Auto-renew remains staff intent, not automatic financial mutation.

## Idempotency, recipients and failure recovery

A PostgreSQL transaction advisory lock serializes runners. It is compatible with transaction pooling; no session-level advisory lock is used. A concurrent invocation records `skipped` and exits successfully. The worker updates reminder markers, but never changes invoice amounts, payment ledgers or subscription lifecycle state.

Each due event has a durable receipt keyed by entity, event kind and due date/instant. Notifications have their existing per-user unique dedupe key. Receipts, notifications, reminder markers and recurring occurrences share a transaction. Repeating a successful run cannot create another notification for that event; changing a due date creates a new reminder cycle. Reverting to an already-processed due date does not resend it. Legacy CRM/finance reminder markers remain respected; only this centralized command should be scheduled.

The audience is evaluated at execution using active accounts, effective permissions and notification preferences. A permitted assignee is preferred for support/CRM; otherwise permitted staff receive the event. No HR notes, ticket messages, secrets or financial amounts are embedded in due messages. If no eligible audience exists, the event is recorded without delivery; later granting access does not replay old events automatically.

Settings → Notifications controls reminder enablement and notice windows. Disabling reminders leaves recurrence enabled. Settings → Security / Jobs provides paginated run history. `job_runs` preserves running/completed/skipped/failed/interrupted state, timestamps, bounded counts and sanitized error class. Failure rolls back the work transaction and records the failure separately; the CLI exits 1. The next successful runner marks abandoned running records older than two hours interrupted. Investigate prolonged running/failed records and correct the cause before retrying; do not remove receipts to force broad re-delivery.

## Development validation

Run `python -m pytest tests/test_operations_jobs.py` with the explicitly authorized disposable test database. Tests cover due-date boundaries, repeated execution, batch progress, revoked permissions, settled records, competing runners, rollback and invalid recurrence isolation. Browser smoke uses a separate owned synthetic schema and checks the resulting notification center and job history. No production jobs were run.

M9's accumulated 75-test PostgreSQL gate includes these regressions at `0009_release_indexes`. Notifications also recheck current entity permissions when read, so later permission revocation hides retained content and unread counts. Use [STAGING_RELEASE.md](STAGING_RELEASE.md) for the isolated operator rehearsal and backup/rollback procedure; run receipts must be preserved with the database backup.
