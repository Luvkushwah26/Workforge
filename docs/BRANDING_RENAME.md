# Guru GlobalHQ branding inventory

## Scope and classification

This branding-only checkpoint follows validated release candidate `f0e6150`. The public product name changes from **WorkForge** to **Guru GlobalHQ**. No architecture, database schema, migration history, routing, permission or business workflow changes are included. The only response presentation changes are public documentation/default labels and downloadable report filenames. Existing API payload structure and behavior remain intact.

The pre-edit inventory covered all **257 tracked files**, including hidden CI/configuration: **114 case-insensitive occurrences on 104 lines**. Matching was case-insensitive, covering all uppercase/lowercase spellings. Each occurrence was classified before editing. Generated dependencies/builds, runtime uploads, ignored local logs/scratch files and Git object history are not release source and were not renamed. Existing database content was not searched/rebranded.

Updated current product copy: login, sidebar/header search, directory/team/Settings labels; HTML title/application-name/description; OpenAPI documentation title; operator and PHP example messages; report download prefixes; current documentation titles/prose; default company name for unconfigured installations; invoice product footer.

Package review: the private npm name is the unbranded `frontend`; package files/lockfiles/dependencies are unchanged. There is no PWA/web manifest. The two tracked SVG assets (`favicon.svg`, `icons.svg`) and existing flame mark contain no old-name text; their artwork is retained. No screenshots or PDF binaries are tracked. Notification/message sources have no additional old-brand display copy requiring a change. Browser-generated PDFs inherit the new document title.

## Retention reasons

Configured company details are business data and remain unchanged. New unconfigured Company Settings default to Guru GlobalHQ. Issued invoice snapshots and the legacy fallback remain immutable; the visible product attribution is **Generated with Guru GlobalHQ**, separate from **Issued by**.

| Code | Reason for retaining the occurrence |
| --- | --- |
| T1 | Existing variable names, test-target guards, example database names and the ignored legacy database filename are deployment/test configuration contracts. Renaming them could disconnect configured services or weaken safety checks. |
| T2 | Live domains, existing checkout/deployment/log paths and libpq service aliases are operational addresses. A public rename does not move infrastructure. |
| T3 | Token and theme storage keys preserve sessions/preferences. Event names preserve permission-refresh and unread-notification behavior, including compatibility tests. |
| T4 | The root JSON service identifier is an existing machine-readable API contract. It is retained; the human-facing OpenAPI title is updated. |
| T5 | The sample integration class is a reusable technical symbol. Existing callers and environment-based configuration continue to work; its explanatory messages use the new brand. |
| T6 | An already-applied migration comment explains legacy issuer preservation. The file, revision and parent chain are immutable for this change. |
| T7 | The historical Render blueprint retains its service name and identifying comment. It is not the authoritative current deployment procedure; no legacy infrastructure configuration is rewritten. |
| H1 | These passages explain preservation of historical legal/financial issuer identity. Rewording them as the current brand would misdescribe historical invoice output. |
| H2 | Invoices predating issuer snapshots retain their original issuer fallback. It now appears under Issued by, with a separate new product footer; no historical financial identity is rewritten. |
| R1 | These explicit legacy-value assertions verify the preserved root service contract or configured/historical issuer identity. They do not assert the old public UI brand. |

## Complete remaining source occurrences

The post-edit scan covers **259 source files** before adding this inventory: **78 retained occurrences on 70 lines**. Every matching source line is listed below; multiple identifiers on a line are included. The inventory itself intentionally quotes the old name/identifiers for traceability and is excluded from that count to avoid self-referential counting. There are no unresolved current-product-branding matches.

Reproduce after committing with `git grep -n -i workforge`. All additional matches in this document are the inventory explanation or copies of the explicitly retained identifiers below.

| File | Matching line(s) | Retained text/identifier(s) | Reason |
| --- | --- | --- | --- |
| [.github/workflows/test.yml](../.github/workflows/test.yml) | 12, 17 | `127.0.0.1:5432/workforge_test_ci`, `WORKFORGE_TEST_DATABASE_URL:`, `workforge_test_ci` | T1 |
| [.gitignore](../.gitignore) | 7 | `backend/workforge.db` | T1 |
| [AGENTS.md](../AGENTS.md) | 53, 57 | `https://workforge-api.classguru.co.in`, `https://workforge.classguru.co.in` | T2 |
| [README.md](../README.md) | 9, 10 | `https://workforge-api.classguru.co.in`, `https://workforge.classguru.co.in` | T2 |
| [README.md](../README.md) | 63, 64, 71, 79 | `WORKFORGE_TEST_AUTHORIZED_TARGET`, `WORKFORGE_TEST_DATABASE_URL`, `workforge_test` | T1 |
| [README.md](../README.md) | 105 | `WorkForge` | H1 |
| [backend/.env.example](../backend/.env.example) | 10, 12, 13 | `ep-xxx.neon.tech/workforge`, `host:5432/workforge`, `localhost:5432/workforge` | T1 |
| [backend/app/main.py](../backend/app/main.py) | 71 | `WorkForge` | T4 |
| [backend/migrations/versions/0008_company_settings_add_issuer_snapshots_and_report_indexes.py](../backend/migrations/versions/0008_company_settings_add_issuer_snapshots_and_report_indexes.py) | 16 | `WorkForge` | T6 |
| [backend/tests/conftest.py](../backend/tests/conftest.py) | 12, 13, 24, 27, 28, 30 | `127.0.0.1:1/workforge_test_not_configured`, `WORKFORGE_TEST_AUTHORIZED_TARGET`, `WORKFORGE_TEST_AUTHORIZED_TARGET.`, `WORKFORGE_TEST_DATABASE_URL`, `workforge_test` | T1 |
| [backend/tests/test_branding.py](../backend/tests/test_branding.py) | 9, 14, 15 | `WorkForge` | R1 |
| [docs/CLASSGURU_SUPPORT_INTEGRATION.md](../docs/CLASSGURU_SUPPORT_INTEGRATION.md) | 91 | `WORKFORGE_API_URL`, `WORKFORGE_CLIENT_CODE`, `WORKFORGE_INTEGRATION_KEY` | T1 |
| [docs/FINANCE_OPERATIONS.md](../docs/FINANCE_OPERATIONS.md) | 27 | `WorkForge` | H1 |
| [docs/MIGRATIONS.md](../docs/MIGRATIONS.md) | 33 | `WORKFORGE_TEST_AUTHORIZED_TARGET`, `WORKFORGE_TEST_DATABASE_URL`, `workforge_test` | T1 |
| [docs/SCHEDULER.md](../docs/SCHEDULER.md) | 16 | `/srv/workforge/backend`, `/var/log/workforge-jobs.log` | T2 |
| [docs/SETTINGS.md](../docs/SETTINGS.md) | 7 | `WorkForge` | H1 |
| [docs/STAGING_RELEASE.md](../docs/STAGING_RELEASE.md) | 33 | `WORKFORGE_TEST_DATABASE_URL` | T1 |
| [docs/STAGING_RELEASE.md](../docs/STAGING_RELEASE.md) | 47, 48 | `workforge_staging`, `workforge_staging_restore` | T2 |
| [docs/V2_IMPLEMENTATION_PLAN.md](../docs/V2_IMPLEMENTATION_PLAN.md) | 5 | `D:/Programming/WorkForge` | T2 |
| [docs/V2_PROGRESS.md](../docs/V2_PROGRESS.md) | 7, 9 | `D:/Programming/WorkForge`, `Kushwah/Documents/Codex/2026-09-08/i-2/outputs/WorkForge` | T2 |
| [docs/V2_PROGRESS.md](../docs/V2_PROGRESS.md) | 111 | `WORKFORGE_TEST_AUTHORIZED_TARGET` | T1 |
| [examples/classguru_support.php](../examples/classguru_support.php) | 5, 94 | `WorkForgeSupportClient` | T5 |
| [examples/classguru_support.php](../examples/classguru_support.php) | 95, 96, 97 | `WORKFORGE_API_URL`, `WORKFORGE_CLIENT_CODE`, `WORKFORGE_INTEGRATION_KEY` | T1 |
| [frontend/public/theme-init.js](../frontend/public/theme-init.js) | 3, 4 | `workforge_theme_`, `workforge_theme_user` | T3 |
| [frontend/src/components/NotificationBell.jsx](../frontend/src/components/NotificationBell.jsx) | 21, 23 | `workforge-notifications-changed` | T3 |
| [frontend/src/components/OperationsSettings.test.jsx](../frontend/src/components/OperationsSettings.test.jsx) | 27, 35 | `workforge-permissions-changed` | T3 |
| [frontend/src/components/RoleSettings.jsx](../frontend/src/components/RoleSettings.jsx) | 20, 30 | `workforge-permissions-changed` | T3 |
| [frontend/src/context/AuthContext.jsx](../frontend/src/context/AuthContext.jsx) | 26, 30, 60, 69, 75, 82, 83 | `workforge-permissions-changed`, `workforge_theme_user`, `workforge_token` | T3 |
| [frontend/src/pages/Branding.test.jsx](../frontend/src/pages/Branding.test.jsx) | 28 | `WorkForge` | R1 |
| [frontend/src/pages/FinanceDetail.jsx](../frontend/src/pages/FinanceDetail.jsx) | 27 | `WorkForge` | H2 |
| [frontend/src/pages/Notifications.jsx](../frontend/src/pages/Notifications.jsx) | 18 | `workforge-notifications-changed` | T3 |
| [frontend/src/pages/ReleaseReadiness.test.jsx](../frontend/src/pages/ReleaseReadiness.test.jsx) | 38 | `workforge-notifications-changed` | T3 |
| [frontend/src/services/api.js](../frontend/src/services/api.js) | 10, 21 | `workforge_token` | T3 |
| [frontend/src/utils/theme.js](../frontend/src/utils/theme.js) | 7, 8 | `workforge_theme_`, `workforge_theme_user` | T3 |
| [frontend/src/utils/theme.test.js](../frontend/src/utils/theme.test.js) | 12, 13 | `workforge_theme_7`, `workforge_theme_8` | T3 |
| [render.yaml](../render.yaml) | 1, 7 | `WorkForge`, `workforge-api` | T7 |

## Validation and release procedure

- Affected PostgreSQL backend regressions: **4 passed, 0 failed, 0 skipped** (125.32s). Two existing upstream test-library deprecation warnings; no application warnings/failures. Covers public labels, unchanged root response, non-mutating company reads, retained stored issuers, authentication, report permission/CSV presentation and issuer snapshot immutability.
- Full frontend: **30 passed** in 16 files via `npm test -- --maxWorkers=2`; `npm run lint` and `npm run build` passed. The first unrestricted run hit four timeout failures; bounding worker concurrency resolved them without changing code/assertions.
- Localhost desktop/mobile: actual login, dashboard, sidebar, Settings, browser title/meta and mobile navigation passed at 1440px/390px; zero page errors or horizontal overflow.
- Browser Print/Save PDF: A4/Letter, three pages each, all 45 line items, client/dates/quantities/rates/totals/payment/status values, new title and footer present. Rendered first/final pages passed visual inspection. Historical issuer preserved. No server-generated PDF endpoint was added.
- Development database: read-only current/head/drift/startup checks passed at sole head **`0009_release_indexes`**. No migration generated or applied for branding; every existing migration file is byte-for-byte unchanged. No data backfill/configuration rewrite occurred.
- Final diff/secret checks passed. Dependency manifests, database model files and migration files remain unchanged. M9 full-suite evidence remains the validated baseline; this branding follow-up did not rerun unrelated backend/migration suites.

The branding checkpoint is ready for the existing [release procedure](STAGING_RELEASE.md), retaining its staging acceptance and later production authorization requirements. Use the new branding commit, rebuild frontend assets and restart the backend through that procedure. Keep existing domains/configuration, verify the visible brand and existing legal issuer settings, and perform the normal release checks. No production deployment or production database access occurred.

Including this inventory, the final scan covers **260 files, 143 matches on 108 lines**: the 78 retained source matches listed above plus 65 intentional quotations/explanations in this report.
