import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { employeeReference, leaveFields } from "../utils/teamFields";
import { humanize } from "../utils/resourceFormat";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState, SearchSelect } from "../components/ResourceUI";

export default function Leave() {
  const { can } = useAuth(); const navigate = useNavigate(); const [params] = useSearchParams();
  const [employeeId, setEmployeeId] = useState(params.get("employee_id") || ""); const [status, setStatus] = useState(""); const [offset, setOffset] = useState(0); const [creating, setCreating] = useState(false);
  const me = useResource(can("leave.view") ? "/employees/me" : null);
  const resource = useResource(can("leave.view") && (can("leave.manage") || me.data) ? "/leave-requests" : null, { employee_id: employeeId || undefined, status: status || undefined, offset, limit: 25 });
  if (!can("leave.view")) return <p role="alert">You do not have permission to view leave.</p>;
  return <div><PageHeader stackOnMobile title="Leave" subtitle="Full-day requests, approvals and retained leave history." action={(me.data || can("leave.manage")) && <Button onClick={() => setCreating(true)}>Request Leave</Button>} />
    <div className="mb-5 grid gap-4 sm:grid-cols-2">{can("leave.manage") && <SearchSelect label="Leave employee" endpoint="/employees" value={employeeId} onChange={(value) => { setEmployeeId(value); setOffset(0); }} />}<Select aria-label="Leave status" value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}><option value="">All statuses</option>{["pending", "approved", "rejected", "cancelled"].map((value) => <option key={value} value={value}>{humanize(value)}</option>)}</Select></div>
    {me.error ? <p role="alert" className="text-priority-high">{me.error}</p> : !me.loading && !me.data && !can("leave.manage") ? <p className="rounded-xl border border-border p-6">Ask an administrator to link an employee profile to request leave.</p> : <><ResourceState resource={resource}><DataTable rows={resource.data?.items || []} columns={[{ key: "id", label: "Request", render: (row) => <Link className="text-accent" to={`/leave/${row.id}`}>Leave #{row.id}</Link> }, { key: "employee_id", label: "Employee", render: (row) => <Link to={`/employees/${row.employee_id}`} className="text-accent">Employee #{row.employee_id}</Link> }, { key: "start_date", label: "From" }, { key: "end_date", label: "Through" }, { key: "status", label: "Status", render: (row) => <span className="rounded-full bg-surface-hover px-2 py-1 text-xs">{humanize(row.status)}</span> }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} /></>}
    {creating && <RecordForm title="Request Leave" fields={[...(can("leave.manage") ? [employeeReference] : []), ...leaveFields]} initial={{ employee_id: employeeId || me.data?.id }} endpoint="/leave-requests" onClose={() => setCreating(false)} onSaved={(row) => { setCreating(false); navigate(`/leave/${row.id}`); }} />}
  </div>;
}
