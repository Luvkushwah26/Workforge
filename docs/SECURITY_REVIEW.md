# V2 release security review

Scope: local development and the explicitly authorized disposable PostgreSQL branch, 2026-09-10. Production, live VPS configuration and real ClassGuru installations were not accessed. This records concrete review results, not a claim of exhaustive penetration testing.

## Authentication and authorization

JWTs retain V1-compatible HMAC signatures and require valid subject/expiry claims. Algorithms are restricted to configured HS256/384/512; malformed/oversized tokens and out-of-range account IDs fail safely. Password inputs respect bcrypt's 72-byte limit. Every authenticated request checks the current account state and effective database permissions. Deactivating an account retains its identity/history while denying existing tokens. React refreshes permissions on focus and periodically; server checks apply immediately.

Logout discards the browser's token. It is not a server-side token blacklist; a copied token remains valid until expiry or account deactivation. React stores the bearer token locally, so keep the application origin free of injected scripts, serve HTTPS and use environment-specific high-entropy signing keys. Existing V1 project/user/category role restrictions remain in addition to dynamic permissions. Administrative changes and login outcomes are audited without passwords or tokens.

## Shared privacy boundaries

Search/calendar/reports/dashboard/activity use permission-filtered SQL, bounded results and the same HR/private-knowledge restrictions as resource views. Notifications reauthorize retained records at read time and on mark-read/mark-all-read; a revoked grant does not expose old task/HR/document content through notification history or counts. Private employee documents require referenced-entity access even for the uploader. Support internal notes and internal knowledge links never enter external serializers.

WorkForge is an internal organization application. Internal domain permissions can authorize access across clients; a client ID is not a separate authentication tenant. External ClassGuru credentials are strictly client scoped, and financial writes validate invoice/payment/subscription/client relationships. Tests cover direct-ID denial, mismatched clients, live revocation and private aggregate/export paths.

## Integration and storage

Integration credentials have high-entropy secrets stored as hashes and are returned only once at issuance/rotation. Revocation, expiry, archived-client denial, rate limits and client/request-ID idempotency are enforced. This uses bearer authentication over HTTPS, not HMAC timestamps; no signature replay-window guarantee is claimed. Identical ticket retries return the existing ticket; changed payloads conflict. Do not blindly retry non-idempotent replies.

Uploads use one storage service, random stored names, extension/signature checks, streaming file limits and an overall declared/chunked request-body limit. Path traversal, symlink escape, direct storage reads and unauthorized document downloads are rejected. Downloads use attachment disposition, no-sniff and private/no-store headers. The API does not publish the uploads directory. Apache storage denial must also be verified during staging. File-type checks are not antivirus scanning; opening untrusted documents remains an operator-controlled workflow.

## Finance, jobs and export

Amounts remain Decimal/Numeric and decimal strings. Issued invoice/client/issuer/price snapshots are immutable. Posted payment writes lock invoices and enforce unique retry/reference rules; concurrent overpayment and simultaneous retries are regression tested. Reversals remain separate auditable rows and restore balances. The durable worker locks competing runs, rolls failed transactions back, records run results and deduplicates notifications using current access. CSV exports use report permissions and escape spreadsheet formulas while preserving decimal strings and currency separation.

## Dependencies and evidence

The review replaced python-jose/its unused ECDSA dependency with PyJWT 2.13.0 and updated FastAPI 0.141.1, Starlette 1.6.0, python-multipart 0.0.32 and pytest 9.0.3. Frontend uses React Router 7.18.3, Vite 8.2.2 and Vitest 4.1.11 with updated transitive packages. The installed backend and locked frontend advisory scans reported **zero known vulnerabilities** on the review date. Sources used for remediation: [FastAPI release notes](https://fastapi.tiangolo.com/release-notes/), [PyJWT changelog](https://pyjwt.readthedocs.io/en/stable/changelog.html), [Starlette advisories](https://github.com/encode/starlette/security/advisories) and [python-multipart releases](https://github.com/Kludex/python-multipart/releases).

PHP 8.5.10 runtime validation found and removed the obsolete `curl_close` call; PHP 8+ releases the handle through object lifetime. See the [PHP manual](https://www.php.net/manual/en/function.curl-close.php). The sample passed actual ticket creation, identical retry, status/read/reply and private-note isolation against the synthetic local backend; its temporary credential was revoked.

Exact final test totals, migration checks, browser coverage and limitations are recorded in [V2_FINAL_AUDIT.md](V2_FINAL_AUDIT.md) and [V2_PROGRESS.md](V2_PROGRESS.md). [STAGING_RELEASE.md](STAGING_RELEASE.md) covers the remaining environment-specific proxy, HTTPS, backup/restore and scheduler acceptance checks.
