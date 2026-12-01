import { humanize } from "../utils/resourceFormat";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { clientFields } from "../utils/customerFields";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { Input, Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState } from "../components/ResourceUI";

export default function Clients() {
  const { can } = useAuth();
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const resource = useResource(can("clients.view") ? "/clients" : null, { search, status: status || undefined, offset, limit: 25 });
  if (!can("clients.view")) return <p role="alert">You do not have permission to view clients.</p>;
  return <div><PageHeader title="Clients" subtitle="Accounts, contacts and the products they use." action={can("clients.create") && <Button onClick={() => setCreating(true)}>New Client</Button>} />
    <div className="mb-5 grid gap-3 sm:grid-cols-[1fr_220px]"><Input aria-label="Search clients" placeholder="Search by name, code, email or phone…" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} /><Select aria-label="Client status" value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}><option value="">Active and inactive</option>{["active", "inactive", "archived"].map((v) => <option key={v} value={v}>{humanize(v)}</option>)}</Select></div>
    <ResourceState resource={resource} empty="No clients match. Add your first client to get started."><DataTable rows={resource.data?.items || []} columns={[{ key: "name", label: "Client", render: (r) => <Link className="font-medium text-accent" to={`/clients/${r.id}`}>{r.name}<span className="block text-xs text-ink-muted">{r.code}</span></Link> }, { key: "email", label: "Email" }, { key: "phone", label: "Phone" }, { key: "city", label: "City" }, { key: "status", label: "Status", render: (r) => humanize(r.status) }]} /></ResourceState>
    <Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {creating && <RecordForm title="New Client" fields={clientFields} endpoint="/clients" onClose={() => setCreating(false)} onSaved={(row) => navigate(`/clients/${row.id}`)} />}
  </div>;
}
