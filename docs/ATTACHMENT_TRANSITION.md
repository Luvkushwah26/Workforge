# V1 attachments and V2 document storage

## Existing storage and migration

V1 stores metadata in `attachments` and resolves files as `Path(UPLOAD_DIR) / stored_filename`. The default `UPLOAD_DIR=../uploads` is relative to the backend working directory. The stored name is a random filename, while `original_filename` is used for downloads. Keep the working directory and configured upload root stable when upgrading; back up PostgreSQL and the directory together.

Migration `0005_support_documents` creates generic document metadata and copies each existing attachment's task association, original/stored filename, content type, size, uploader and created timestamp. It retains every original attachment row and file. It does **not** rename, move, read, rewrite or delete files. Each document links back through a unique `legacy_attachment_id`. An unknown NULL legacy timestamp remains unchanged in the original row; the new document receives its migration timestamp and `details.legacy_created_at="unknown"`.

The migration has been designed for both fresh databases and the M4 upgrade path. The PostgreSQL migration test creates a synthetic V1 file before upgrading and verifies both its legacy and document download routes afterward. Production uploads were not accessed by this development task.

## URL and permission transition

The V1 routes and response contracts remain:

- `GET/POST /tasks/{id}/attachments`
- `GET /attachments/{id}/download`
- `DELETE /attachments/{id}`

New task uploads also create their document record, using one shared storage service. Upload/download retain the legacy team-wide task visibility policy through `tasks.view`. Removing a task attachment requires its uploader or `tasks.manage`; other document types require their owning module's permissions. Support file removal requires the uploader or support assignment permission. Client documents require `clients.view` for reading and `clients.edit` for changes. External integration downloads additionally verify the exact client/ticket association and shared visibility.

**Security change:** the old public StaticFiles `/uploads` mount is replaced by an authenticated compatibility route at `/uploads/{stored_filename}`. Existing paths still resolve to registered files when requested with a valid staff bearer token and entity permission. Anonymous bookmarks, direct `<img>` URLs and third-party embeds can no longer bypass authorization. The existing WorkForge task UI already downloads via authenticated Axios requests and requires no URL rewrite. Other consumers must switch to authenticated downloads or the new external client-scoped API; do not restore public directory serving to keep anonymous links alive. No authorization tokens should be placed in query strings. Ensure Apache does not independently expose the upload directory in any future release.

## Shared files, removal and recovery

Documents supports company, client, project, task and support files with categories, tags and string metadata. Later module migrations register invoice, expense, employee and knowledge article access rules. Storage paths never come from request parameters; directory traversal, drive prefixes, escaping symlinks, unsafe filenames, unsupported extensions, oversized streams and mismatched recognized file signatures are rejected. Downloads force attachment disposition and `nosniff`.

Routine removal hides a document and retains its file and metadata for recovery. Legacy deletion also removes the corresponding active attachment row, preserving its file in the retained document inventory. Task deletion retains that inventory before legacy cascades run. No automatic file-purge job is installed. Define a reviewed retention/purge policy and backup procedure before reclaiming disk space. A filesystem/DB backup must include retained files as well as active files. Do not run ad-hoc folder cleanup or rely on database rollback alone to restore erased uploads.
