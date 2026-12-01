import { useState } from "react";
import { Link } from "react-router-dom";
import { useResource } from "../hooks/useResource";
import { errorMessage } from "../utils/errors";
import { entityUrl } from "../utils/entities";
import api from "../services/api";
import { humanize, localDate } from "../utils/resourceFormat";
import Button from "./Button";
import Modal from "./Modal";
import { Field, Input, Select, Textarea } from "./Fields";

export function ResourceState({ resource, children, empty = "No records found." }) {
  if (resource.error) return <div role="alert" className="rounded-xl border border-border p-5 text-priority-high">{resource.error} <Button variant="secondary" onClick={resource.reload}>Retry</Button></div>;
  if (resource.loading) return <p role="status" className="py-8 text-ink-muted">Loading…</p>;
  if (!resource.data || (resource.data.items && !resource.data.items.length)) return <p className="rounded-xl border border-dashed border-border p-8 text-center text-ink-muted">{empty}</p>;
  return children;
}

export function Pagination({ total = 0, offset, setOffset, limit = 25 }) {
  return <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-sm text-ink-muted"><span>{total ? `${offset + 1}–${Math.min(offset + limit, total)} of ${total}` : "0 records"}</span><div className="flex gap-2"><Button variant="secondary" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - limit))}>Previous</Button><Button variant="secondary" disabled={offset + limit >= total} onClick={() => setOffset(offset + limit)}>Next</Button></div></div>;
}

export function DataTable({ rows, columns }) {
  return <div className="overflow-x-auto rounded-xl border border-border bg-surface"><table className="w-full text-left text-sm"><thead className="bg-surface-hover text-xs uppercase text-ink-muted"><tr>{columns.map((column) => <th key={column.key} className="px-4 py-3 font-medium">{column.label}</th>)}</tr></thead><tbody className="divide-y divide-border">{rows.map((row) => <tr key={row.id} className="hover:bg-surface-hover">{columns.map((column) => <td className="px-4 py-3" key={column.key}>{column.render ? column.render(row) : row[column.key] ?? "—"}</td>)}</tr>)}</tbody></table></div>;
}

export function SearchSelect({ label, endpoint, value, onChange, required, disabled }) {
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const resource = useResource(endpoint, { search, offset, limit: 25 });
  const options = resource.data?.items || [];
  return <div className="space-y-2"><Input aria-label={`Search ${label}`} placeholder={`Search ${label.toLowerCase()}…`} disabled={disabled} value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />
    <Field label={label}><Select required={required} disabled={disabled} value={value ?? ""} onChange={(e) => onChange(e.target.value)}><option value="">Select {label.toLowerCase()}</option>{value && !options.some((o) => String(o.id) === String(value)) && <option value={value}>Selected #{value}</option>}{options.map((o) => <option key={o.id} value={o.id}>{o.code ? `${o.code} · ` : ""}{o.name || o.title || o.subject || o.number || `Record #${o.id}`}</option>)}</Select></Field>
    {resource.loading && <p className="text-xs text-ink-muted">Loading options…</p>}{resource.error && <p role="alert" className="text-xs text-priority-high">{resource.error}</p>}
    {(resource.data?.total > 25 || offset > 0) && <div className="flex gap-3 text-xs"><button type="button" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 25))}>Previous options</button><button type="button" disabled={offset + 25 >= resource.data.total} onClick={() => setOffset(offset + 25)}>More options</button></div>}
  </div>;
}

export function RecordForm({ title, fields, initial = {}, endpoint, method = "post", onClose, onSaved, extra = {}, confirmSave }) {
  const [values, setValues] = useState(() => Object.fromEntries(fields.map((f) => {
    let value = initial[f.key] ?? f.default ?? (f.type === "checkbox" ? false : "");
    if (f.type === "datetime-local" && value) { const date = new Date(value); value = new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16); }
    if (f.type === "tags" && Array.isArray(value)) value = value.join(", ");
    if (f.type === "metadata" && value && typeof value === "object") value = JSON.stringify(value, null, 2);
    return [f.key, value];
  })));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const payload = { ...extra };
      for (const field of fields) {
      const value = values[field.key];
      payload[field.key] = field.type === "tags" ? value.split(",").map((v) => v.trim()).filter(Boolean) : field.type === "metadata" ? JSON.parse(value || "{}") : value === "" ? field.emptyValue ?? null : field.type === "reference" || field.type === "number" ? Number(value) : field.type === "datetime-local" ? new Date(value).toISOString() : value;
      }
      const confirmation = confirmSave?.(payload);
      if (confirmation && !window.confirm(confirmation)) return;
      const result = await api[method](endpoint, payload); onSaved(result.data);
    }
    catch (e) { setError(e instanceof SyntaxError ? "Metadata must be a valid JSON object." : errorMessage(e)); }
    finally { setBusy(false); }
  }
  return <Modal title={title} onClose={() => { if (!busy) onClose(); }} width="max-w-3xl"><form onSubmit={save} className="space-y-5">{error && <p role="alert" className="text-priority-high">{error}</p>}<fieldset disabled={busy} className="grid gap-4 sm:grid-cols-2">{fields.map((field) => {
    const change = (value) => setValues((v) => ({ ...v, [field.key]: value }));
    if (field.type === "reference") return <SearchSelect key={field.key} label={field.label} endpoint={field.endpoint} required={field.required} value={values[field.key]} onChange={change} disabled={busy} />;
    if (field.type === "checkbox") return <label key={field.key} className="flex items-center gap-2 text-sm"><input type="checkbox" checked={values[field.key]} onChange={(e) => change(e.target.checked)} />{field.label}</label>;
    const props = { value: values[field.key], onChange: (e) => change(e.target.value), required: field.required, maxLength: field.maxLength || 200, min: field.min, step: field.step };
    return <div key={field.key} className={["textarea", "metadata"].includes(field.type) ? "sm:col-span-2" : ""}><Field label={field.label}>{field.options ? <Select {...props}>{field.options.map((v) => <option key={v} value={v}>{humanize(v)}</option>)}</Select> : ["textarea", "metadata"].includes(field.type) ? <Textarea {...props} maxLength={field.maxLength || 20000} /> : <Input {...props} type={field.type === "money" ? "number" : field.type === "tags" ? "text" : field.type || "text"} step={field.type === "money" ? "0.01" : field.step} />}</Field></div>;
  })}</fieldset><div className="flex justify-end gap-3"><Button type="button" variant="secondary" disabled={busy} onClick={onClose}>Cancel</Button><Button disabled={busy}>{busy ? "Saving…" : "Save"}</Button></div></form></Modal>;
}

export function ConfirmAction({ title, message, endpoint, onClose, onSaved, method = "post" }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function confirm() { setBusy(true); try { const result = await api[method](endpoint); onSaved(result.data); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); } }
  return <Modal title={title} onClose={() => { if (!busy) onClose(); }}><p className="mb-5 text-sm text-ink-muted">{message}</p>{error && <p role="alert">{error}</p>}<div className="flex justify-end gap-3"><Button variant="secondary" disabled={busy} onClick={onClose}>Cancel</Button><Button disabled={busy} onClick={confirm}>{busy ? "Working…" : "Confirm"}</Button></div></Modal>;
}

export function EntityActivity({ type, id, actorId }) {
  const [offset, setOffset] = useState(0);
  const resource = useResource("/activity", { entity_type: type, entity_id: id, actor_id: actorId, offset, limit: 25 });
  return <><ResourceState resource={resource} empty="No recorded activity yet."><ul className="space-y-3">{resource.data?.items.map((event) => <li key={event.id} className="rounded-xl border border-border bg-surface p-4"><p className="font-medium">{humanize(event.action.replaceAll(".", " "))}</p><p className="text-sm text-ink-muted">{localDate(event.created_at)} · User #{event.actor_id || "system"}</p>{event.details?.fields && <p className="text-sm">Changed: {event.details.fields.map(humanize).join(", ")}</p>}{event.details?.client_id && <Link className="text-accent" to={entityUrl("client", event.details.client_id)}>Open client</Link>}</li>)}</ul></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></>;
}
