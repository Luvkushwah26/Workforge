import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { humanize, localDate } from "../utils/resourceFormat";
import { ticketFields, ticketPriorities } from "../utils/supportFields";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { Input, Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState, SearchSelect } from "../components/ResourceUI";

const queues = { all: "All Tickets", mine: "My Tickets", unassigned: "Unassigned", open: "Open", waiting: "Waiting for Client", resolved: "Resolved", closed: "Closed" };

export default function Support() {
  const { can } = useAuth();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [creating, setCreating] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const queue = Object.hasOwn(queues, params.get("queue")) ? params.get("queue") : "all";
  const offset = Math.max(0, Number(params.get("offset")) || 0);
  const resource = useResource(can("support.view") ? "/support/tickets" : null, { ...Object.fromEntries(params), queue, offset, limit: 25 });
  function filter(key, value) { const next = new URLSearchParams(params); if (value) next.set(key, value); else next.delete(key); if (key !== "offset") next.delete("offset"); setParams(next); }
  if (!can("support.view")) return <p role="alert">You do not have permission to view support tickets.</p>;
  return <div><PageHeader title="Support" subtitle="Keep client issues moving toward resolution." action={can("support.create") && <Button onClick={() => setCreating(true)}>New Ticket</Button>} />
    <nav aria-label="Support queues" className="mb-5 flex gap-2 overflow-x-auto pb-2">{Object.entries(queues).map(([key, label]) => <Button key={key} className="shrink-0" variant={queue === key ? "primary" : "secondary"} onClick={() => filter("queue", key)}>{label}</Button>)}</nav>
    <div className="mb-4 flex flex-wrap gap-3"><Input className="sm:max-w-sm" aria-label="Search support" placeholder="Search subject, ticket number or client…" value={params.get("search") || ""} onChange={(e) => filter("search", e.target.value)} /><Select className="sm:max-w-44" aria-label="Support priority" value={params.get("priority") || ""} onChange={(e) => filter("priority", e.target.value)}><option value="">All priorities</option>{ticketPriorities.map((p) => <option key={p} value={p}>{humanize(p)}</option>)}</Select><Button variant="secondary" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>More filters</Button></div>
    {expanded && <div className="mb-5 grid gap-4 rounded-xl border border-border p-4 sm:grid-cols-3">{[["client_id", "Client", "/support/clients"], ["category_id", "Category", "/support/categories"], ["assigned_to", "Assignee", "/directory/users"]].map(([key, label, endpoint]) => <SearchSelect key={key} label={label} endpoint={endpoint} value={params.get(key) || ""} onChange={(v) => filter(key, v)} />)}</div>}
    <ResourceState resource={resource} empty="No tickets match this queue."><DataTable rows={resource.data?.items || []} columns={[{ key: "subject", label: "Ticket", render: (r) => <Link className="font-medium text-accent" to={`/support/${r.id}`}>{r.subject}<span className="block text-xs text-ink-muted">{r.number} · Client #{r.client_id}</span></Link> }, { key: "status", label: "Status", render: (r) => humanize(r.status) }, { key: "priority", label: "Priority", render: (r) => humanize(r.priority) }, { key: "assigned_to", label: "Assignee", render: (r) => r.assigned_to ? `User #${r.assigned_to}` : "Unassigned" }, { key: "sla_due_at", label: "SLA due", render: (r) => localDate(r.sla_due_at) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={(n) => filter("offset", String(n))} />
    {creating && <RecordForm title="New Support Ticket" fields={can("support.assign") ? ticketFields : ticketFields.filter((f) => f.key !== "assigned_to")} initial={{ client_id: params.get("client_id") || "" }} endpoint="/support/tickets" onClose={() => setCreating(false)} onSaved={(row) => navigate(`/support/${row.id}`)} />}
  </div>;
}
