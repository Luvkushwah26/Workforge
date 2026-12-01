import { humanize, localDate } from "../utils/resourceFormat";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import { followupFields, leadFields, opportunityFields } from "../utils/customerFields";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { Select } from "../components/Fields";
import { ConfirmAction, DataTable, EntityActivity, Pagination, RecordForm, ResourceState } from "../components/ResourceUI";

function Followups({ kind, record, editable }) {
  const { user } = useAuth();
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const target = { [kind === "leads" ? "lead_id" : "opportunity_id"]: record.id };
  const resource = useResource("/crm/followups", { ...target, offset, limit: 25 });
  async function change(row, status) { setBusy(true); setError(""); try { await api.patch(`/crm/followups/${row.id}/status`, { status }); resource.reload(); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); } }
  return <section><div className="mb-4 flex justify-between"><h2 className="font-semibold">Follow-ups</h2>{editable && <Button onClick={() => setEditing({ assigned_to: record.assigned_to || user.id })}>Add Follow-up</Button>}</div>{error && <p role="alert">{error}</p>}
    <ResourceState resource={resource} empty="No follow-ups scheduled."><ul className="space-y-3">{resource.data?.items.map((r) => <li key={r.id} className="flex flex-wrap items-start justify-between gap-4 rounded-xl border border-border bg-surface p-4"><div><p className="font-medium">{r.subject}</p><p className="text-sm text-ink-muted">{localDate(r.due_at)} · Assigned user #{r.assigned_to}</p>{r.notes && <p className="mt-2 whitespace-pre-wrap text-sm">{r.notes}</p>}</div>{editable ? <div className="flex gap-2"><Select aria-label={`Status for ${r.subject}`} value={r.status} disabled={busy} onChange={(e) => change(r, e.target.value)}>{["pending", "completed", "cancelled"].map((v) => <option key={v} value={v}>{humanize(v)}</option>)}</Select><Button variant="secondary" onClick={() => setEditing(r)}>Edit</Button></div> : humanize(r.status)}</li>)}</ul></ResourceState>
    <Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {editing && <RecordForm title={editing.id ? "Edit Follow-up" : "New Follow-up"} fields={followupFields} initial={editing} extra={target} endpoint={`/crm/followups${editing.id ? `/${editing.id}` : ""}`} method={editing.id ? "put" : "post"} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}
  </section>;
}

function LeadOpportunities({ lead }) {
  const { can } = useAuth();
  const navigate = useNavigate();
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const resource = useResource("/crm/opportunities", { lead_id: lead.id, offset, limit: 25 });
  return <><div className="mb-4 flex justify-between"><h2 className="font-semibold">Opportunities</h2>{can("crm.create") && <Button onClick={() => setCreating(true)}>Add Opportunity</Button>}</div><ResourceState resource={resource} empty="No opportunities linked to this lead."><DataTable rows={resource.data?.items || []} columns={[{ key: "title", label: "Opportunity", render: (r) => <Link className="text-accent" to={`/crm/opportunities/${r.id}`}>{r.title}</Link> }, { key: "stage", label: "Stage", render: (r) => humanize(r.stage) }, { key: "expected_value", label: "Expected value (INR)" }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {creating && <RecordForm title="New Opportunity" fields={opportunityFields} initial={{ lead_id: lead.id, client_id: lead.converted_client_id, assigned_to: lead.assigned_to, product_id: lead.product_id }} endpoint="/crm/opportunities" onClose={() => setCreating(false)} onSaved={(row) => navigate(`/crm/opportunities/${row.id}`)} />}</>;
}

export default function CRMDetail({ kind }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const { can } = useAuth();
  const resource = useResource(can("crm.view") ? `/crm/${kind}/${id}` : null);
  const [tab, setTab] = useState("overview");
  const [editing, setEditing] = useState(false);
  const [converting, setConverting] = useState(false);
  const row = resource.data;
  const fields = kind === "leads" ? leadFields : opportunityFields;
  if (!can("crm.view")) return <p role="alert">You do not have permission to view CRM.</p>;
  return <div><Link className="mb-4 inline-block text-sm text-accent" to={`/crm?view=${kind}`}>CRM / {humanize(kind)}</Link><ResourceState resource={resource}>{row && <>
    <PageHeader title={row.name || row.title} subtitle={`${humanize(row.stage)} · INR ${row.expected_value}`} action={<div className="flex flex-wrap gap-2">{can("crm.edit") && <Button onClick={() => setEditing(true)}>Edit</Button>}{kind === "leads" && !row.converted_client_id && can("crm.edit") && can("clients.create") && <Button variant="secondary" onClick={() => setConverting(true)}>Convert to Client</Button>}</div>} />
    {(row.converted_client_id || row.client_id) && can("clients.view") && <Link className="mb-5 block rounded-xl border border-border bg-accent-muted p-4 text-accent" to={`/clients/${row.converted_client_id || row.client_id}`}>Open linked client →</Link>}
    <nav aria-label="Sales record sections" className="mb-5 flex gap-2 overflow-x-auto border-b border-border pb-3">{["overview", "followups", ...(kind === "leads" ? ["opportunities"] : []), "activity"].map((v) => <Button key={v} variant={tab === v ? "primary" : "ghost"} onClick={() => setTab(v)}>{humanize(v)}</Button>)}</nav>
    {tab === "overview" && <dl className="grid gap-5 rounded-xl border border-border bg-surface p-6 sm:grid-cols-2">{fields.map((f) => <div key={f.key} className={f.type === "textarea" ? "sm:col-span-2" : ""}><dt className="text-xs font-medium uppercase text-ink-muted">{f.label}</dt><dd className="mt-1 break-words whitespace-pre-wrap text-sm">{f.type === "datetime-local" ? localDate(row[f.key]) : row[f.key] ?? "—"}</dd></div>)}</dl>}
    {tab === "followups" && <Followups key={`${kind}-${id}`} kind={kind} record={row} editable={can("crm.edit")} />}{tab === "opportunities" && <LeadOpportunities lead={row} />}{tab === "activity" && <EntityActivity type={kind === "leads" ? "lead" : "opportunity"} id={Number(id)} />}
    {editing && <RecordForm title={`Edit ${kind === "leads" ? "Lead" : "Opportunity"}`} fields={row.converted_client_id ? fields.map((f) => f.key === "stage" ? { ...f, options: ["won"] } : f) : fields} initial={row} method="put" endpoint={`/crm/${kind}/${id}`} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); resource.reload(); }} />}
    {converting && <ConfirmAction title="Convert lead to client" message="Create a client and primary contact from this lead, mark it won and link its opportunities? The lead and its history will remain available." endpoint={`/crm/leads/${id}/convert`} onClose={() => setConverting(false)} onSaved={(client) => navigate(`/clients/${client.id}`)} />}
  </>}</ResourceState></div>;
}
