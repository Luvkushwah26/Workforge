# ClassGuru support integration

This repository implements the **WorkForge API** and an example PHP client. It does not contain or modify ClassGuru. Use a development installation and the authorized development WorkForge backend for integration testing.

## Provisioning and authentication

An administrator with `settings.manage` opens a client profile → Integrations → Create Credential. Alternatively, `POST /clients/{client_id}/integration-credentials` with staff JWT authentication accepts `{ "name": "Institute installation", "expires_at": null }`. The response includes a one-time `api_key`; normal client/credential responses never include the key or hash. Store the key in server-side secret configuration, outside the web root and source control. Use HTTPS; never send the key in a URL or browser JavaScript.

Every external request uses:

```http
Authorization: Bearer <one-time-integration-key>
Content-Type: application/json
```

Keys contain a random public identifier and 256 bits of random secret material; only its SHA-256 hash is stored. Authentication uses constant-time digest comparison. This is bearer authentication, not a timestamped signature protocol. Credential expiry, explicit revocation, client active status, throttling and creation idempotency are enforced server-side. Identical creation retries are intentionally accepted; do not reuse a request ID for another issue.

Staff can `POST /clients/{client_id}/integration-credentials/{id}/rotate` to issue a replacement and revoke the old key atomically, or `POST .../{id}/revoke`. Rotation takes effect immediately; update the installation configuration. Give installations separate credentials. Inactive/archived clients, expired keys and revoked keys are rejected. The current limit is **120 authenticated external requests per credential per hour**, enforced in PostgreSQL across backend processes. A reverse proxy should additionally cap request bodies and unauthenticated traffic before a future separately authorized deployment.

## Create a ticket

`POST /integrations/classguru/tickets`

```json
{
  "external_client_id": "CG-0001",
  "request_id": "persisted-local-support-request-123",
  "subject": "Unable to generate a report",
  "description": "Steps to reproduce and the observed error, without passwords.",
  "category": "General",
  "priority": "normal",
  "contact": { "name": "Contact Person", "phone": "+91-example", "email": "contact@example.test" },
  "domain": "institute.example.test",
  "source_metadata": { "module": "reports", "version": "example" }
}
```

`external_client_id` must match the credential's WorkForge client code. It is not the database primary key. `request_id` (1–120 characters) must be saved by ClassGuru **before** submission and reused for retries. Subject is 1–200 characters; description 1–20,000. Priorities are `low`, `normal`, `high`, `urgent`. Category names are configurable; seeded names include General, ClassGuru, Biometric, WhatsApp, Mobile App, Server and Billing. Contact, domain and metadata are optional. Metadata permits up to 20 string fields, keys up to 100 characters and values up to 1,000; credential-like keys are rejected. Do not submit secrets in any field.

First submission returns **201**; an identical retry returns **200** with `Idempotent-Replay: true`. The uniqueness boundary is `(client_id, request_id)`, including across credential rotation. Reusing the ID with a different validated payload returns **409**. A client row lock and database unique constraint prevent concurrent duplicate creation. There are no partial ticket/activity writes on failure.

Example response (timestamps abbreviated here only for readability):

```json
{
  "id": 123,
  "number": "WF-00123",
  "subject": "Unable to generate a report",
  "description": "Steps to reproduce and the observed error, without passwords.",
  "priority": "normal",
  "status": "open",
  "created_at": "2026-09-08T10:00:00Z",
  "updated_at": "2026-09-08T10:00:00Z",
  "resolved_at": null
}
```

## Ticket updates and attachments

All endpoints below use the same bearer key and reject tickets belonging to another client with 404.

| Method and path | Behavior |
| --- | --- |
| `GET /integrations/classguru/tickets/{id}` | Public ticket status/details. |
| `GET .../{id}/messages?offset=0&limit=25` | Public messages only, paginated `{items,total,offset,limit}`; maximum 100. |
| `POST .../{id}/messages` | `{ "content": "Client reply" }`; 201. The API cannot create internal notes. |
| `GET .../{id}/attachments` | Only explicitly shared and non-deleted attachments; paginated. |
| `POST .../{id}/attachments` | Multipart form with field `file`; 201. Do not send JSON Content-Type for multipart. |
| `GET .../{id}/attachments/{document_id}/download` | Authorized file download; no public storage paths. |

Internal staff notes are excluded by SQL filters **and** separate response schemas. Staff-only attachment names, metadata and bytes are also excluded. External attachments are public to that client's integration; staff uploads default to staff-only until explicitly shared at upload time. Closed/resolved tickets must be reopened by staff before public replies/uploads. A client reply moves Waiting for Client to In Progress. Reply/upload POSTs do not implement creation idempotency; handle their retries separately.

Default upload maximum is 10 MB (`MAX_UPLOAD_MB`). Allowed extensions: jpg/jpeg/png/gif/webp, PDF, ZIP, doc/docx/xls/xlsx/ppt/pptx, txt. New files receive random stored names, bounded streaming size checks, extension/content checks and authenticated attachment downloads. Storage is shared with WorkForge Documents; files are not executed or archive-extracted. See [attachment transition](ATTACHMENT_TRANSITION.md).

## Errors and PHP example

Errors use FastAPI's `{ "detail": ... }` shape; validation detail may be a row/field error array.

| Code | Meaning and action |
| --- | --- |
| 400 | Invalid file name/type/content/size. Correct the upload. |
| 401 | Missing, incorrect, expired or disabled key; client integration disabled. Check server configuration. |
| 403 | Submitted client code does not match the authenticated client. |
| 404 | Resource unavailable to this client, including staff-only documents. |
| 409 | Idempotency conflict or ticket state requiring staff action. |
| 413 | Complete request exceeds the configured body limit. Reduce the upload/payload. |
| 422 | Invalid/missing field or unknown/inactive category. |
| 429 | Rate limit; respect `Retry-After`. |
| 5xx/network timeout | For ticket creation, retry with the **same** saved request ID and payload. |

See [examples/classguru_support.php](../examples/classguru_support.php). Configure `WORKFORGE_API_URL`, `WORKFORGE_INTEGRATION_KEY` and `WORKFORGE_CLIENT_CODE` on the ClassGuru server. The example checks TLS, rejects redirects, sets timeouts and never logs credentials. Its CLI example requires an explicit stable request ID; it does not modify ClassGuru or automatically submit tickets when included.

The example requires PHP 8+ with cURL. M9 validated syntax and actual create/retry/read/reply requests using PHP 8.5.10 against the isolated synthetic local WorkForge API; internal staff notes remained invisible and the temporary credential was revoked afterward. `allowLocalHttp` is for explicitly enabled loopback testing only. Use the normal HTTPS default on a real installation. The complete request limit is `MAX_UPLOAD_MB + 1` MiB, including multipart overhead; individual files retain their configured limit.
