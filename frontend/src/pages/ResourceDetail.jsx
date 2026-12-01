import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { resourceConfig } from "../utils/teamFields";
import { humanize, localDate } from "../utils/resourceFormat";
import { moneyLabel } from "../utils/financeFields";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { EntityActivity, RecordForm, ResourceState } from "../components/ResourceUI";
import DocumentsPanel from "../components/DocumentsPanel";
import LinkedTasks from "../components/LinkedTasks";

export default function ResourceDetail({ kind }) {
  const { id } = useParams(); const { can, user } = useAuth(); const config = resourceConfig[kind];
  const resource = useResource(can(`${config.permission}.view`) ? `${config.endpoint}/${id}` : null);
  const [editing, setEditing] = useState(false); const [tab, setTab] = useState("overview");
  const row = resource.data;
  const category = useResource(config.catalog && row?.category_id ? `${config.catalog}/${row.category_id}` : null);
  const privateAccess = kind !== "employees" || can("employees.manage") || row?.user_id === user.id;
  if (!can(`${config.permission}.view`)) return <p role="alert">You do not have permission to view this resource.</p>;
  function value(key, item) {
    if (key === "category_id") return category.data?.name || `Category #${item}`;
    if (key === "cost") return item == null ? "—" : moneyLabel(item, row.currency);
    if (key === "employee_id" || key === "manager_id") return item ? <Link className="text-accent" to={`/employees/${item}`}>Employee #{item}</Link> : "—";
    if (key === "client_id" && item) return can("clients.view") ? <Link className="text-accent" to={`/clients/${item}`}>Client #{item}</Link> : `Client #${item}`;
    return Array.isArray(item) ? item.join(", ") || "—" : item ?? "—";
  }
  return <div><Link className="mb-4 inline-block text-sm text-accent" to={`/${kind}`}>{config.title} / Detail</Link><ResourceState resource={resource}>{row && <>
    <PageHeader stackOnMobile title={row.name || row.title} subtitle={`${row.code || "Internal article"} · ${humanize(row.status)}`} action={can(`${config.permission}.manage`) && <Button onClick={() => setEditing(true)}>Edit {config.singular}</Button>} />
    {kind === "employees" && <div className="mb-5 flex flex-wrap gap-4 text-sm">{(can("attendance.manage") || row.user_id === user.id) && <Link className="text-accent" to={`/attendance?employee_id=${id}`}>Attendance</Link>}{(can("leave.manage") || row.user_id === user.id) && <Link className="text-accent" to={`/leave?employee_id=${id}`}>Leave requests</Link>}</div>}
    <nav aria-label="Resource sections" className="mb-5 flex flex-wrap gap-2">{["overview", ...(kind === "employees" && row.user_id && can("tasks.view") ? ["tasks"] : []), ...(privateAccess ? ["documents", "activity"] : [])].map((name) => <Button key={name} variant={tab === name ? "primary" : "ghost"} onClick={() => setTab(name)}>{humanize(name)}</Button>)}</nav>
    {tab === "tasks" && kind === "employees" && row.user_id && can("tasks.view") && <LinkedTasks userId={row.user_id} />}
    {kind === "assets" && row.expiry_date && <Link className="mb-4 inline-block text-sm text-accent" to={`/calendar?date=${row.expiry_date}&kind=asset`}>View renewal calendar</Link>}
    {tab === "overview" && <><dl className="grid gap-5 rounded-xl border border-border bg-surface p-5 sm:grid-cols-2">{config.fields.filter((field) => !["content", "name", "title"].includes(field.key) && (field.key !== "notes" || kind !== "employees" || can("employees.manage"))).map((field) => <div key={field.key}><dt className="text-xs uppercase text-ink-muted">{field.label}</dt><dd className="mt-1 break-words whitespace-pre-wrap text-sm">{value(field.key, row[field.key])}</dd></div>)}{kind === "knowledge" && <div><dt className="text-xs text-ink-muted">Author</dt><dd className="text-sm">User #{row.author_id}</dd></div>}<div><dt className="text-xs text-ink-muted">Last updated</dt><dd className="text-sm">{localDate(row.updated_at)}</dd></div></dl>{kind === "knowledge" && <article className="mt-5 whitespace-pre-wrap break-words rounded-xl border border-border bg-surface p-6 text-sm leading-7">{row.content}</article>}</>}
    {tab === "documents" && privateAccess && <DocumentsPanel entityType={config.entity} entityId={Number(id)} />}{tab === "activity" && privateAccess && <EntityActivity type={config.entity} id={Number(id)} />}
    {editing && <RecordForm title={`Edit ${config.singular}`} initial={row} fields={config.fields} method="put" endpoint={`${config.endpoint}/${id}`} confirmSave={(payload) => payload.status !== row.status && ["inactive", "terminated", "retired", "lost", "archived"].includes(payload.status) ? `Change this ${config.singular.toLowerCase()} to ${humanize(payload.status)}? Existing history and documents will be retained.` : null} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); resource.reload(); }} />}
  </>}</ResourceState></div>;
}
