import { humanize, localDate } from "../utils/resourceFormat";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { clientFields, contactFields, installationFields } from "../utils/customerFields";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import DocumentsPanel from "../components/DocumentsPanel";
import ClientIntegration from "../components/ClientIntegration";
import FinanceList from "./FinanceList";
import { ConfirmAction, DataTable, EntityActivity, Pagination, RecordForm, ResourceState } from "../components/ResourceUI";

function ClientSection({ clientId, kind, editable }) {
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState(null);
  const [removing, setRemoving] = useState(null);
  const resource = useResource(`/clients/${clientId}/${kind}`, { offset, limit: 25 });
  const title = kind === "installations" ? "Products" : humanize(kind);
  const fields = kind === "contacts" ? contactFields : kind === "installations" ? installationFields : [{ key: "content", label: "Note", type: "textarea", required: true }];
  const columns = kind === "contacts" ? [{ key: "name", label: "Contact", render: (r) => <>{r.name}{r.is_primary && <span className="ml-2 rounded bg-accent-muted px-2 py-1 text-xs text-accent">Primary</span>}</> }, { key: "designation", label: "Designation" }, { key: "phone", label: "Phone" }, { key: "email", label: "Email" }] : [{ key: "product_id", label: "Product", render: (r) => r.product?.name || `Product #${r.product_id}` }, { key: "domain", label: "Domain" }, { key: "version", label: "Version" }, { key: "status", label: "Status", render: (r) => humanize(r.status) }, { key: "features", label: "Integrations", render: (r) => [r.biometric_enabled && "Biometric", r.whatsapp_enabled && "WhatsApp", r.mobile_app_enabled && "Mobile App"].filter(Boolean).join(", ") || "—" }];
  if (editable) columns.push({ key: "actions", label: "Actions", render: (r) => <div className="flex gap-2"><Button variant="ghost" onClick={() => setEditing(r)}>Edit</Button>{kind === "contacts" && <Button variant="ghost" onClick={() => setRemoving(r)}>Remove</Button>}</div> });
  return <section><div className="mb-4 flex justify-between gap-3"><h2 className="font-semibold">{title}</h2>{editable && <Button onClick={() => setEditing({})}>{kind === "contacts" ? "Add Contact" : kind === "installations" ? "Add Product" : "Add Note"}</Button>}</div>
    <ResourceState resource={resource} empty={`No ${title.toLowerCase()} yet.`}>{kind === "notes" ? <ul className="space-y-3">{resource.data?.items.map((r) => <li key={r.id} className="rounded-xl border border-border bg-surface p-5"><p className="whitespace-pre-wrap">{r.content}</p><p className="mt-3 text-xs text-ink-muted">{localDate(r.created_at)} · User #{r.author_id}</p></li>)}</ul> : <DataTable rows={resource.data?.items || []} columns={columns} />}</ResourceState>
    <Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {editing && <RecordForm title={`${editing.id ? "Edit" : "Add"} ${kind === "contacts" ? "Contact" : kind === "installations" ? "Product Installation" : "Note"}`} fields={fields} initial={editing} endpoint={`/clients/${clientId}/${kind}${editing.id ? `/${editing.id}` : ""}`} method={editing.id ? "put" : "post"} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}
    {removing && <ConfirmAction title="Remove contact" message={`Remove ${removing.name} from this client?`} method="delete" endpoint={`/clients/${clientId}/contacts/${removing.id}`} onClose={() => setRemoving(null)} onSaved={() => { setRemoving(null); resource.reload(); }} />}
  </section>;
}

function ClientTasks({ clientId }) {
  const [offset, setOffset] = useState(0);
  const resource = useResource("/tasks/", { client_id: clientId, offset, limit: 25 });
  return <><div className="mb-4 flex justify-between"><h2 className="font-semibold">Tasks</h2><Link className="text-accent" to={`/tasks?client_id=${clientId}`}>Manage client tasks</Link></div><ResourceState resource={resource} empty="No tasks linked to this client."><DataTable rows={resource.data?.items || []} columns={[{ key: "title", label: "Task", render: (r) => <Link className="text-accent" to={`/tasks/${r.id}`}>{r.title}</Link> }, { key: "status", label: "Status", render: (r) => humanize(r.status) }, { key: "deadline", label: "Deadline", render: (r) => localDate(r.deadline) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></>;
}

function ClientSupport({ clientId }) {
  const [offset, setOffset] = useState(0);
  const resource = useResource("/support/tickets", { client_id: clientId, offset, limit: 25 });
  return <><div className="mb-4 flex justify-between"><h2 className="font-semibold">Support</h2><Link className="text-accent" to={`/support?client_id=${clientId}`}>Manage client tickets</Link></div><ResourceState resource={resource} empty="No support tickets for this client."><DataTable rows={resource.data?.items || []} columns={[{ key: "number", label: "Ticket", render: (r) => <Link className="text-accent" to={`/support/${r.id}`}>{r.number} · {r.subject}</Link> }, { key: "status", label: "Status", render: (r) => humanize(r.status) }, { key: "priority", label: "Priority", render: (r) => humanize(r.priority) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></>;
}

export default function ClientDetail() {
  const { id } = useParams();
  const { can } = useAuth();
  const resource = useResource(can("clients.view") ? `/clients/${id}` : null);
  const [tab, setTab] = useState("overview");
  const [editing, setEditing] = useState(false);
  const [archive, setArchive] = useState(false);
  const row = resource.data;
  if (!can("clients.view")) return <p role="alert">You do not have permission to view clients.</p>;
  const editable = row?.status !== "archived" && can("clients.edit");
  return <div><Link className="mb-4 inline-block text-sm text-accent" to="/clients">Clients / Profile</Link><ResourceState resource={resource}>{row && <>
    <PageHeader title={row.name} subtitle={`${row.code} · ${humanize(row.status)}`} action={<div className="flex flex-wrap gap-2">{editable && <Button onClick={() => setEditing(true)}>Edit Client</Button>}{can("clients.delete") && <Button variant="secondary" onClick={() => setArchive(true)}>{row.status === "archived" ? "Restore" : "Archive"}</Button>}</div>} />
    <nav aria-label="Client sections" className="mb-6 flex gap-2 overflow-x-auto border-b border-border pb-3">{["overview", "contacts", "installations", ...(can("tasks.view") ? ["tasks"] : []), ...(can("support.view") ? ["support"] : []), ...(can("subscriptions.view") ? ["subscriptions"] : []), ...(can("billing.view") ? ["invoices", "payments"] : []), "documents", "notes", "activity", ...(can("settings.manage") ? ["integrations"] : [])].map((value) => <Button key={value} variant={tab === value ? "primary" : "ghost"} onClick={() => setTab(value)} aria-current={tab === value ? "page" : undefined}>{value === "installations" ? "Products" : humanize(value)}</Button>)}</nav>
    {tab === "overview" && <dl className="grid gap-5 rounded-xl border border-border bg-surface p-6 sm:grid-cols-2">{clientFields.map((field) => <div key={field.key} className={field.type === "textarea" ? "sm:col-span-2" : ""}><dt className="text-xs font-medium uppercase text-ink-muted">{field.label}</dt><dd className="mt-1 break-words whitespace-pre-wrap text-sm">{field.type === "url" && row[field.key] ? <a className="text-accent" href={row[field.key]} target="_blank" rel="noreferrer">{row[field.key]}</a> : row[field.key] || "—"}</dd></div>)}</dl>}
    {["contacts", "installations", "notes"].includes(tab) && <ClientSection key={tab} clientId={id} kind={tab} editable={editable} />}
    {tab === "tasks" && <ClientTasks clientId={id} />}{tab === "activity" && <EntityActivity type="client" id={Number(id)} />}
    {tab === "documents" && <DocumentsPanel entityType="client" entityId={Number(id)} />}{tab === "support" && <ClientSupport clientId={id} />}{tab === "integrations" && <ClientIntegration client={row} />}
    {["subscriptions", "invoices", "payments"].includes(tab) && <FinanceList key={tab} kind={tab} clientId={id} embedded />}
    {editing && <RecordForm title="Edit Client" fields={clientFields} initial={row} endpoint={`/clients/${id}`} method="put" onClose={() => setEditing(false)} onSaved={() => { setEditing(false); resource.reload(); }} />}
    {archive && <ConfirmAction title={row.status === "archived" ? "Restore client" : "Archive client"} message={row.status === "archived" ? "Restore this client to active status?" : "Archive this client? Existing contacts, tasks and account history remain available."} endpoint={`/clients/${id}/${row.status === "archived" ? "restore" : "archive"}`} onClose={() => setArchive(false)} onSaved={() => { setArchive(false); resource.reload(); }} />}
  </>}</ResourceState></div>;
}
