import { useState } from "react";
import { Link } from "react-router-dom";
import { useResource } from "../hooks/useResource";
import { DataTable, Pagination, RecordForm, ResourceState } from "./ResourceUI";
import { humanize, localDate } from "../utils/resourceFormat";
import Button from "./Button";

const companyFields = [
  { key: "name", label: "Company name", required: true, maxLength: 200 },
  { key: "legal_name", label: "Legal name", maxLength: 200, emptyValue: "" },
  { key: "address", label: "Address", type: "textarea", maxLength: 2000, emptyValue: "" },
  { key: "email", label: "Company email", type: "email", maxLength: 254 },
  { key: "phone", label: "Company phone", maxLength: 40, emptyValue: "" },
  { key: "website", label: "Website", type: "url", maxLength: 2000 },
  { key: "tax_id", label: "Tax identifier", maxLength: 80, emptyValue: "" },
  { key: "default_currency", label: "Default currency (ISO code)", required: true, maxLength: 3 },
];
const reminderFields = [{ key: "enabled", label: "Enable due-event notifications", type: "checkbox" },
  ...[["subscription_days", "Subscription notice (days)"], ["invoice_days", "Invoice notice (days)"], ["support_hours", "Support SLA notice (hours)"], ["asset_days", "Asset renewal notice (days)"]].map(([key, label]) => ({ key, label, type: "number", min: 0, required: true }))];

export function CompanySettings({ onSaved }) {
  return <Configuration onSaved={onSaved} title="Company" endpoint="/settings/company" fields={companyFields} note="Issuer details are copied into invoices when saved and finalized on issue. Changes here never rewrite issued invoices. Existing invoices retain their original WorkForge issuer." />;
}
export function ReminderSettings() {
  return <Configuration title="Operational Reminders" endpoint="/settings/reminders" fields={reminderFields} note="One scheduled worker sends these in-app reminders. Changing a notice window does not resend already processed events. Recurring tasks continue when reminders are disabled." />;
}
function Configuration({ title, endpoint, fields, note, onSaved }) {
  const resource = useResource(endpoint); const [editing, setEditing] = useState(false);
  return <section className="rounded-xl border border-border bg-surface p-5"><h2 className="mb-4 font-semibold">{title}</h2><p className="mb-5 text-sm text-ink-muted">{note}</p><ResourceState resource={resource}>{resource.data && <><dl className="mb-5 grid gap-4 sm:grid-cols-2">{fields.map((field) => <div key={field.key}><dt className="text-xs text-ink-muted">{field.label}</dt><dd className="break-words whitespace-pre-wrap text-sm">{typeof resource.data[field.key] === "boolean" ? resource.data[field.key] ? "Enabled" : "Disabled" : resource.data[field.key] || "—"}</dd></div>)}</dl><Button variant="secondary" onClick={() => setEditing(true)}>Edit {title}</Button></>}</ResourceState>{editing && <RecordForm title={`Edit ${title}`} fields={fields} initial={resource.data} endpoint={endpoint} method="put" onClose={() => setEditing(false)} onSaved={() => { setEditing(false); resource.reload(); onSaved?.(); }} />}</section>;
}

export function JobHistory() {
  const [offset, setOffset] = useState(0); const resource = useResource("/operations/jobs", { offset, limit: 25 });
  return <section className="mt-6"><div className="mb-4 flex items-center justify-between"><h2 className="font-semibold">Operational job history</h2><Button variant="secondary" onClick={resource.reload}>Refresh jobs</Button></div><p className="mb-4 text-sm text-ink-muted">Schedule <code>python run_jobs.py --limit 25</code> from the backend environment. No production schedule is configured by this screen. A running record older than two hours is investigated as stale; the next successful worker marks it interrupted.</p><ResourceState resource={resource} empty="No worker runs recorded yet."><DataTable rows={resource.data?.items || []} columns={[{ key: "id", label: "Run" }, { key: "status", label: "Status", render: (row) => humanize(row.status) }, { key: "started_at", label: "Started", render: (row) => localDate(row.started_at) }, { key: "summary", label: "Results", render: (row) => row.error_code || (row.summary.reason ? humanize(row.summary.reason) : `${row.summary.events || 0} events · ${row.summary.notifications || 0} notifications · ${row.summary.recurring_tasks || 0} tasks`) }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></section>;
}

export function SystemSettings() {
  const resource = useResource("/settings/system");
  return <section className="rounded-xl border border-border bg-surface p-5"><h2 className="mb-4 font-semibold">System configuration</h2><ResourceState resource={resource}>{resource.data && <dl className="grid gap-4 sm:grid-cols-2">{Object.entries(resource.data).map(([key, value]) => <div key={key}><dt className="text-xs text-ink-muted">{humanize(key)}</dt><dd className="break-words text-sm">{Array.isArray(value) ? value.join(", ") : value}</dd></div>)}</dl>}</ResourceState><p className="mt-5 text-sm text-ink-muted">Business timezone and authentication/storage credentials are operator-managed environment settings. Changing the timezone requires an operational review of attendance and deadlines.</p><Link className="mt-4 inline-block text-sm text-accent" to="/profile">Manage your password and profile</Link></section>;
}
