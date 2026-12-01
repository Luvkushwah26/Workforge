import { humanize, localDate } from "../utils/resourceFormat";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import { leadFields, opportunityFields, stages } from "../utils/customerFields";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { Input, Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState } from "../components/ResourceUI";

function PipelineColumn({ stage, kind, search, revision, onMove, editable }) {
  const [offset, setOffset] = useState(0);
  const resource = useResource(`/crm/${kind}`, { stage, search, offset, limit: 25, revision });
  return <section className="w-72 shrink-0 rounded-xl border border-border bg-surface p-3" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { const id = Number(e.dataTransfer.getData("text/plain")); if (id && editable) onMove(id, stage); }}><h2 className="mb-4 text-sm font-semibold">{humanize(stage)} <span className="text-ink-muted">{resource.data?.total ?? "…"}</span></h2>
    <ResourceState resource={resource} empty="No records in this stage."><ul className="space-y-3">{resource.data?.items.map((row) => <li key={row.id} draggable={editable && !row.converted_client_id} onDragStart={(e) => e.dataTransfer.setData("text/plain", String(row.id))} className="space-y-2 rounded-lg border border-border bg-bg p-3"><Link className="font-medium text-accent" to={`/crm/${kind}/${row.id}`}>{row.name || row.title}</Link><p className="text-sm text-ink-muted">{row.organization || "Sales opportunity"}</p><p className="text-sm">INR {row.expected_value}</p>{editable && <Select aria-label={`Stage for ${row.name || row.title}`} value={row.stage} disabled={!!row.converted_client_id} onChange={(e) => onMove(row.id, e.target.value)}>{stages.map((v) => <option key={v} value={v}>{humanize(v)}</option>)}</Select>}</li>)}</ul></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
  </section>;
}

export default function CRM() {
  const { can } = useAuth();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const kind = ["leads", "opportunities", "followups"].includes(params.get("view")) ? params.get("view") : "leads";
  const [search, setSearch] = useState("");
  const [layout, setLayout] = useState("pipeline");
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const resource = useResource(can("crm.view") && (kind === "followups" || layout === "list") ? `/crm/${kind}` : null, { search, offset, limit: 25, revision });
  if (!can("crm.view")) return <p role="alert">You do not have permission to view CRM.</p>;
  async function move(id, stage) { setBusy(true); setError(""); try { await api.patch(`/crm/${kind}/${id}/stage`, { stage }); setRevision((v) => v + 1); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); } }
  return <div><PageHeader title="CRM" subtitle="Move conversations toward lasting client relationships." action={kind !== "followups" && can("crm.create") && <Button onClick={() => setCreating(true)}>New {kind === "leads" ? "Lead" : "Opportunity"}</Button>} />
    <div className="mb-5 flex flex-wrap gap-2">{["leads", "opportunities", "followups"].map((v) => <Button key={v} variant={kind === v ? "primary" : "secondary"} onClick={() => { setParams({ view: v }); setOffset(0); }}>{humanize(v)}</Button>)}</div>
    {kind !== "followups" && <div className="mb-5 flex flex-wrap gap-3"><Input className="sm:max-w-sm" aria-label="Search CRM" placeholder="Search sales records…" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />{["pipeline", "list"].map((v) => <Button key={v} variant={layout === v ? "primary" : "secondary"} onClick={() => setLayout(v)}>{humanize(v)}</Button>)}</div>}
    {error && <p role="alert" className="mb-4 text-priority-high">{error}</p>}
    {kind === "followups" ? <><ResourceState resource={resource} empty="No follow-ups scheduled. Add a follow-up from a lead or opportunity."><DataTable rows={resource.data?.items || []} columns={[{ key: "subject", label: "Follow-up", render: (r) => <Link className="text-accent" to={`/crm/${r.lead_id ? "leads" : "opportunities"}/${r.lead_id || r.opportunity_id}`}>{r.subject}</Link> }, { key: "due_at", label: "Due", render: (r) => localDate(r.due_at) }, { key: "status", label: "Status", render: (r) => humanize(r.status) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></> : layout === "pipeline" ? <div className="flex gap-4 overflow-x-auto pb-4" aria-label="Sales pipeline" aria-busy={busy}>{stages.map((stage) => <PipelineColumn key={`${kind}-${stage}-${search}`} stage={stage} kind={kind} search={search} revision={revision} onMove={move} editable={!busy && can("crm.edit")} />)}</div> : <><ResourceState resource={resource}><DataTable rows={resource.data?.items || []} columns={[{ key: "name", label: kind === "leads" ? "Lead" : "Opportunity", render: (r) => <Link className="text-accent" to={`/crm/${kind}/${r.id}`}>{r.name || r.title}</Link> }, { key: "stage", label: "Stage", render: (r) => humanize(r.stage) }, { key: "expected_value", label: "Expected value (INR)" }, { key: "updated_at", label: "Updated", render: (r) => localDate(r.updated_at) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></>}
    {creating && <RecordForm title={`New ${kind === "leads" ? "Lead" : "Opportunity"}`} fields={kind === "leads" ? leadFields : opportunityFields} endpoint={`/crm/${kind}`} onClose={() => setCreating(false)} onSaved={(row) => navigate(`/crm/${kind}/${row.id}`)} />}
  </div>;
}
