import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import { documentFields, documentTargets } from "../utils/documentFields";
import { humanize, localDate } from "../utils/resourceFormat";
import { formatFileSize } from "../utils/format";
import Button from "./Button";
import Modal from "./Modal";
import { Field, Input, Select } from "./Fields";
import { ConfirmAction, DataTable, Pagination, RecordForm, ResourceState, SearchSelect } from "./ResourceUI";

function UploadDocument({ entityType, entityId, onClose, onSaved }) {
  const { can } = useAuth();
  const [type, setType] = useState(() => entityType || Object.entries(documentTargets).find(([, value]) => can(value.write))?.[0] || "company");
  const [target, setTarget] = useState(entityId || "");
  const [category, setCategory] = useState("");
  const [file, setFile] = useState(null);
  const [shared, setShared] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const choices = Object.entries(documentTargets).filter(([, value]) => can(value.write));
  async function submit(event) {
    event.preventDefault(); setError(""); setBusy(true);
    const data = new FormData(); data.append("file", file); data.append("entity_type", type);
    if (type !== "company") data.append("entity_id", target);
    if (category) data.append("category_id", category);
    data.append("is_internal", String(!shared));
    try { await api.post("/documents", data); onSaved(); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }
  return <Modal title="Upload Document" onClose={() => { if (!busy) onClose(); }}><form onSubmit={submit} className="space-y-4">{error && <p role="alert" className="text-priority-high">{error}</p>}<fieldset disabled={busy} className="space-y-4">
    {!entityType && <Field label="Document belongs to"><Select value={type} onChange={(e) => { setType(e.target.value); setTarget(""); }}>{choices.map(([key]) => <option value={key} key={key}>{humanize(key)}</option>)}</Select></Field>}
    {type !== "company" && !entityId && <SearchSelect label="Linked record" endpoint={documentTargets[type].endpoint} value={target} onChange={setTarget} required disabled={busy} />}
    <SearchSelect label="Document category" endpoint="/document-categories" value={category} onChange={setCategory} disabled={busy} />
    <Field label="File"><Input type="file" required accept=".jpg,.jpeg,.png,.gif,.webp,.pdf,.zip,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt" onChange={(e) => setFile(e.target.files[0])} /></Field>
    <p className="text-xs text-ink-muted">Up to 10 MB by default. Files are downloaded through permission checks.</p>
    {type === "support_ticket" && <label className="flex gap-2 text-sm"><input type="checkbox" checked={shared} onChange={(e) => setShared(e.target.checked)} /> Share this attachment with the client integration</label>}
  </fieldset><Button disabled={busy || !file}>{busy ? "Uploading…" : "Upload"}</Button></form></Modal>;
}

export default function DocumentsPanel({ entityType, entityId }) {
  const { can, user } = useAuth();
  const [search, setSearch] = useState("");
  const [tag, setTag] = useState("");
  const [category, setCategory] = useState("");
  const [type, setType] = useState(entityType || "");
  const [offset, setOffset] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [editing, setEditing] = useState(null);
  const [removing, setRemoving] = useState(null);
  const [error, setError] = useState("");
  const resource = useResource("/documents", { entity_type: entityType || type || undefined, entity_id: entityId || undefined, search, tag: tag || undefined, category_id: category || undefined, offset, limit: 25 });
  const writable = entityType ? can(documentTargets[entityType]?.write) : Object.values(documentTargets).some((value) => can(value.write));
  function canEdit(row) { return can(documentTargets[row.entity_type]?.write) && (row.entity_type !== "task" || row.uploaded_by === user.id || can("tasks.manage")) && (row.entity_type !== "support_ticket" || row.uploaded_by === user.id || can("support.assign")); }
  async function download(row) {
    setError("");
    try { const response = await api.get(`/documents/${row.id}/download`, { responseType: "blob" }); const url = URL.createObjectURL(response.data); const a = document.createElement("a"); a.href = url; a.download = row.original_filename; a.click(); URL.revokeObjectURL(url); }
    catch (e) { setError(errorMessage(e)); }
  }
  return <section><div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="font-semibold">Documents</h2>{writable && <Button onClick={() => setUploading(true)}>Upload Document</Button>}</div>
    <div className="mb-4 grid gap-3 sm:grid-cols-2"><Input aria-label="Search documents" placeholder="Search document titles…" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} /><Input aria-label="Filter document tag" placeholder="Filter by tag…" value={tag} onChange={(e) => { setTag(e.target.value); setOffset(0); }} />{!entityType && <Field label="Document type"><Select value={type} onChange={(e) => { setType(e.target.value); setOffset(0); }}><option value="">All permitted documents</option>{Object.entries(documentTargets).filter(([, target]) => can(target.read)).map(([key]) => <option key={key} value={key}>{humanize(key)}</option>)}</Select></Field>}<SearchSelect label="Category filter" endpoint="/document-categories" value={category} onChange={(v) => { setCategory(v); setOffset(0); }} /></div>
    {error && <p role="alert" className="text-priority-high">{error}</p>}
    <ResourceState resource={resource} empty="No documents match these filters."><DataTable rows={resource.data?.items || []} columns={[{ key: "title", label: "Document", render: (r) => <div><Link className="font-medium text-accent" to={`/documents/${r.id}`}>{r.title}</Link><p className="text-xs text-ink-muted">{r.tags.join(", ")}</p>{r.entity_type === "support_ticket" && <p className="text-xs">{r.is_internal ? "Staff only" : "Shared with client"}</p>}</div> }, { key: "entity_type", label: "Linked to", render: (r) => humanize(r.entity_type) }, { key: "size", label: "Size", render: (r) => formatFileSize(r.size) }, { key: "created_at", label: "Uploaded", render: (r) => localDate(r.created_at) }, { key: "actions", label: "Actions", render: (r) => <div className="flex gap-2"><Button variant="ghost" onClick={() => download(r)}>Download</Button>{canEdit(r) && <><Button variant="ghost" onClick={() => setEditing(r)}>Edit</Button><Button variant="ghost" onClick={() => setRemoving(r)}>Remove</Button></>}</div> }]} /></ResourceState>
    <Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {uploading && <UploadDocument entityType={entityType} entityId={entityId} onClose={() => setUploading(false)} onSaved={() => { setUploading(false); resource.reload(); }} />}
    {editing && <RecordForm title="Edit Document" fields={documentFields} initial={editing} method="put" endpoint={`/documents/${editing.id}`} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}
    {removing && <ConfirmAction title="Remove document" message="Remove this document from normal access? Its file and recovery metadata will be retained." method="delete" endpoint={`/documents/${removing.id}`} onClose={() => setRemoving(null)} onSaved={() => { setRemoving(null); resource.reload(); }} />}
  </section>;
}
