import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { financeConfig, moneyLabel } from "../utils/financeFields";
import { humanize } from "../utils/resourceFormat";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Input, Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState } from "../components/ResourceUI";
import InvoiceEditor from "../components/InvoiceEditor";

export default function FinanceList({ kind, clientId, subscriptionId, embedded = false }) {
  const config = financeConfig[kind];
  const context = useResource("/operations/context");
  const { can } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(null);
  const targetClient = clientId || params.get("client_id") || undefined;
  const resource = useResource(can(`${config.permission}.view`) ? `/${kind}` : null, { search, status: status || undefined, client_id: targetClient, subscription_id: subscriptionId || params.get("subscription_id") || undefined, offset, limit: 25 });
  if (!can(`${config.permission}.view`)) return <p role="alert">You do not have permission to view {config.title.toLowerCase()}.</p>;
  const columns = [{ key: "id", label: config.singular, render: (r) => <Link className="text-accent" to={`/${kind}/${r.id}`}>{r.number || r.vendor || `${config.singular} #${r.id}`}</Link> }];
  if (kind !== "expenses") columns.push({ key: "client_id", label: "Client", render: (r) => can("clients.view") ? <Link className="text-accent" to={`/clients/${r.client_id}`}>Client #{r.client_id}</Link> : `Client #${r.client_id}` });
  if (kind === "subscriptions") columns.push({ key: "plan_id", label: "Plan", render: (r) => `Plan #${r.plan_id}` }, { key: "expiry_date", label: "Expiry" });
  else columns.push({ key: kind === "invoices" ? "due_date" : "date", label: kind === "invoices" ? "Due date" : "Date" });
  columns.push({ key: "amount", label: "Amount", render: (r) => moneyLabel(r.total ?? r.final_amount ?? r.amount, r.currency) });
  if (kind === "invoices") columns.push({ key: "outstanding", label: "Outstanding", render: (r) => moneyLabel(r.outstanding, r.currency) });
  if (kind !== "payments") columns.push({ key: "status", label: "Status", render: (r) => humanize(r.display_status || r.status) });
  const saved = (row) => { setCreating(null); resource.reload(); if (!embedded) navigate(`/${kind}/${row.id}`); };
  return <section><PageHeader stackOnMobile title={config.title} subtitle={embedded ? undefined : kind === "payments" ? "Recorded payments are retained as an immutable ledger." : "Search and manage client accounts and company spending."} action={can(`${config.permission}.manage`) && <Button onClick={() => setCreating({ request_id: crypto.randomUUID() })}>New {config.singular}</Button>} /><div className="mb-5 flex flex-wrap gap-3"><Input aria-label={`Search ${config.title.toLowerCase()}`} placeholder={`Search ${config.title.toLowerCase()}…`} className="max-w-sm" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />{config.statuses && <Select aria-label="Status filter" className="max-w-xs" value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}><option value="">{kind === "expenses" ? "Recorded expenses" : "All statuses"}</option>{config.statuses.map((s) => <option key={s} value={s}>{humanize(s)}</option>)}</Select>}</div><ResourceState resource={resource}><DataTable rows={resource.data?.items || []} columns={columns} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />{creating && (kind === "invoices" ? <InvoiceEditor initial={{ subscription_id: subscriptionId }} defaultCurrency={context.data?.default_currency} clientId={targetClient} onClose={() => setCreating(null)} onSaved={saved} /> : <RecordForm title={`New ${config.singular}`} fields={config.fields} initial={{ client_id: targetClient, currency: context.data?.default_currency }} extra={kind === "payments" ? creating : {}} endpoint={`/${kind}`} onClose={() => setCreating(null)} onSaved={saved} />)}</section>;
}
