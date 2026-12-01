import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import { humanize, localDate } from "../utils/resourceFormat";
import { ticketFields, ticketStatuses } from "../utils/supportFields";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { Field, Select } from "../components/Fields";
import { EntityActivity, RecordForm, ResourceState, SearchSelect } from "../components/ResourceUI";
import TicketConversation from "../components/TicketConversation";
import TicketKnowledge from "../components/TicketKnowledge";
import DocumentsPanel from "../components/DocumentsPanel";

export default function SupportDetail() {
  const { id } = useParams();
  const { can } = useAuth();
  const [tab, setTab] = useState("conversation");
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const resource = useResource(can("support.view") ? `/support/tickets/${id}` : null);
  const row = resource.data;
  if (!can("support.view")) return <p role="alert">You do not have permission to view support tickets.</p>;
  async function mutate(method, action, payload) { setBusy(true); setError(""); try { await api[method](`/support/tickets/${id}/${action}`, payload); resource.reload(); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); } }
  return <div><Link className="mb-4 block text-sm text-accent" to="/support">Support / Ticket</Link><ResourceState resource={resource}>{row && <>
    <PageHeader title={row.subject} subtitle={`${row.number} · ${humanize(row.priority)} priority · ${humanize(row.source)}`} action={can("support.assign") && <Button onClick={() => setEditing(true)}>Edit Ticket</Button>} />
    <div className="mb-5 grid gap-4 rounded-xl border border-border bg-surface p-5 sm:grid-cols-3"><div><p className="text-xs text-ink-muted">Client</p>{can("clients.view") ? <Link className="text-accent" to={`/clients/${row.client_id}`}>Client #{row.client_id}</Link> : <p>Client #{row.client_id}</p>}<p className="mt-3 text-xs text-ink-muted">Created {localDate(row.created_at)}</p><p className="text-xs text-ink-muted">SLA due {localDate(row.sla_due_at)}</p>{row.resolved_at && <p className="text-xs text-ink-muted">Resolved {localDate(row.resolved_at)}</p>}</div>
      <Field label="Ticket status"><Select value={row.status} disabled={busy || !can("support.reply")} onChange={(e) => mutate("patch", "status", { status: e.target.value })}>{ticketStatuses.map((status) => <option key={status} value={status} disabled={!can("support.close") && (["resolved", "closed"].includes(status) || ["resolved", "closed"].includes(row.status))}>{humanize(status)}</option>)}</Select></Field>
      {can("support.assign") ? <SearchSelect label="Assigned support user" endpoint="/directory/users" value={row.assigned_to || ""} disabled={busy} onChange={(v) => mutate("put", "assignment", { assigned_to: v ? Number(v) : null })} /> : <p className="text-sm">{row.assigned_to ? `Assigned user #${row.assigned_to}` : "Unassigned"}</p>}
      <p className="whitespace-pre-wrap break-words text-sm sm:col-span-3">{row.description}</p>
    </div>{error && <p role="alert" className="mb-4 text-priority-high">{error}</p>}
    <nav aria-label="Ticket sections" className="mb-5 flex flex-wrap gap-2">{["conversation", "attachments", ...(can("knowledge.view") ? ["knowledge"] : []), "activity"].map((v) => <Button key={v} variant={v === tab ? "primary" : "ghost"} onClick={() => setTab(v)}>{humanize(v)}</Button>)}</nav>
    {tab === "knowledge" && can("knowledge.view") && <TicketKnowledge ticketId={Number(id)} />}{tab === "conversation" && <TicketConversation key={id} ticket={row} />}{tab === "attachments" && <DocumentsPanel entityType="support_ticket" entityId={Number(id)} />}{tab === "activity" && <EntityActivity type="support_ticket" id={Number(id)} />}
    {editing && <RecordForm title="Edit Support Ticket" fields={ticketFields.filter((f) => f.key !== "client_id")} initial={row} extra={{ client_id: row.client_id }} method="put" endpoint={`/support/tickets/${id}`} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); resource.reload(); }} />}
  </>}</ResourceState></div>;
}
