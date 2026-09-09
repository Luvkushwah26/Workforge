import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { resourceConfig } from "../utils/teamFields";
import { humanize } from "../utils/resourceFormat";
import { moneyLabel } from "../utils/financeFields";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Input, Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState, SearchSelect } from "../components/ResourceUI";

export default function ResourceList({ kind }) {
  const config = resourceConfig[kind];
  const { can } = useAuth(); const navigate = useNavigate();
  const [search, setSearch] = useState(""); const [status, setStatus] = useState("");
  const [category, setCategory] = useState(""); const [tag, setTag] = useState(""); const [expiry, setExpiry] = useState("");
  const [offset, setOffset] = useState(0); const [creating, setCreating] = useState(false);
  const resource = useResource(can(`${config.permission}.view`) ? config.endpoint : null, { search, status: status || undefined, category_id: category || undefined, tag: tag || undefined, expiry_before: expiry || undefined, offset, limit: 25 });
  if (!can(`${config.permission}.view`)) return <p role="alert">You do not have permission to view {config.title.toLowerCase()}.</p>;
  const columns = [{ key: "name", label: config.singular, render: (row) => <Link className="font-medium text-accent" to={`/${kind}/${row.id}`}>{row.code && <span className="mr-2 text-xs text-ink-muted">{row.code}</span>}{row.name || row.title}</Link> }];
  if (kind === "employees") columns.push({ key: "department", label: "Department" }, { key: "designation", label: "Designation" });
  if (kind === "knowledge") columns.push({ key: "tags", label: "Tags", render: (row) => row.tags.join(", ") });
  if (kind === "assets") columns.push({ key: "provider", label: "Provider" }, { key: "expiry_date", label: "Renewal / expiry" }, { key: "cost", label: "Cost", render: (row) => row.cost == null ? "—" : moneyLabel(row.cost, row.currency) });
  columns.push({ key: "status", label: "Status", render: (row) => <span className="rounded-full bg-surface-hover px-2 py-1 text-xs">{humanize(row.status)}</span> });
  return <section><PageHeader stackOnMobile title={config.title} subtitle={kind === "employees" ? "Employee profiles and login accounts are managed separately." : kind === "knowledge" ? "Find and share internal working knowledge." : "Company equipment, services and renewal dates."} action={can(`${config.permission}.manage`) && <Button onClick={() => setCreating(true)}>New {config.singular}</Button>} />
    <div className="mb-5 grid gap-3 sm:grid-cols-2"><Input aria-label={`Search ${config.title.toLowerCase()}`} placeholder="Search…" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} /><Select aria-label="Status filter" value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}><option value="">All visible statuses</option>{config.statuses.map((value) => <option key={value} value={value}>{humanize(value)}</option>)}</Select>{config.catalog && <SearchSelect label="Category filter" endpoint={config.catalog} value={category} onChange={(value) => { setCategory(value); setOffset(0); }} />}{kind === "knowledge" && <Input aria-label="Article tag filter" placeholder="Filter by tag…" value={tag} onChange={(e) => { setTag(e.target.value); setOffset(0); }} />}{kind === "assets" && <label className="text-sm">Expires on or before<Input aria-label="Expires on or before" type="date" value={expiry} onChange={(e) => { setExpiry(e.target.value); setOffset(0); }} /></label>}</div>
    <ResourceState resource={resource}><DataTable rows={resource.data?.items || []} columns={columns} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {creating && <RecordForm title={`New ${config.singular}`} fields={config.fields} endpoint={config.endpoint} onClose={() => setCreating(false)} onSaved={(row) => { setCreating(false); navigate(`/${kind}/${row.id}`); }} />}
  </section>;
}
