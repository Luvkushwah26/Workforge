import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import { correctionFields, durationLabel, employeeReference } from "../utils/teamFields";
import { humanize, localDate } from "../utils/resourceFormat";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Input, Select } from "../components/Fields";
import { DataTable, Pagination, RecordForm, ResourceState, SearchSelect } from "../components/ResourceUI";
import AttendanceClock from "../components/AttendanceClock";
import ReviewDialog from "../components/ReviewDialog";

function Corrections({ employeeId, revision, onChanged }) {
  const { can, user } = useAuth(); const [offset, setOffset] = useState(0); const [status, setStatus] = useState("pending"); const [review, setReview] = useState(null);
  const me = useResource("/employees/me");
  const resource = useResource("/attendance/corrections", { employee_id: employeeId || undefined, status: status || undefined, offset, limit: 25, revision });
  return <section><div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="font-semibold">Attendance corrections</h2><Select aria-label="Correction status" value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}><option value="">All statuses</option>{["pending", "approved", "rejected"].map((value) => <option key={value} value={value}>{humanize(value)}</option>)}</Select></div>
    <ResourceState resource={resource} empty="No corrections match these filters."><ul className="space-y-4">{resource.data?.items.map((row) => <li key={row.id} className="rounded-xl border border-border bg-surface p-5"><div className="flex flex-wrap justify-between gap-3"><h3 className="font-medium">Correction #{row.id} · {row.date}</h3><span className="rounded-full bg-surface-hover px-2 py-1 text-xs">{humanize(row.status)}</span></div><p className="mt-2 text-sm">Employee #{row.employee_id} · Requested {humanize(row.attendance_status)}</p><p className="mt-2 text-sm">{localDate(row.check_in)} → {localDate(row.check_out)}</p><p className="my-3 whitespace-pre-wrap break-words text-sm">{row.reason}</p>{row.review_note && <p className="text-sm text-ink-muted">Review: {row.review_note}</p>}{row.before && <details className="mt-3 text-sm"><summary>Original attendance</summary><p>{localDate(row.before.check_in)} → {localDate(row.before.check_out)} · {humanize(row.before.status)}</p></details>}{row.status === "pending" && can("attendance.manage") && row.requested_by !== user.id && row.employee_id !== me.data?.id && <div className="mt-3 flex gap-3"><Button onClick={() => setReview({ row, status: "approved" })}>Approve Correction</Button><Button variant="secondary" onClick={() => setReview({ row, status: "rejected" })}>Reject Correction</Button></div>}</li>)}</ul></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {review && <ReviewDialog subject={`Correction #${review.row.id}`} status={review.status} endpoint={`/attendance/corrections/${review.row.id}/review`} onClose={() => setReview(null)} onSaved={() => { setReview(null); resource.reload(); onChanged(); }} />}
  </section>;
}

export default function Attendance() {
  const { can } = useAuth(); const [params] = useSearchParams();
  const [employeeId, setEmployeeId] = useState(params.get("employee_id") || "");
  const [month, setMonth] = useState(new Date().toLocaleDateString("en-CA").slice(0, 7));
  const [tab, setTab] = useState(params.has("correction") ? "corrections" : "calendar"); const [creating, setCreating] = useState(false); const [revision, setRevision] = useState(0);
  const me = useResource(can("attendance.view") ? "/employees/me" : null);
  const selected = employeeId || me.data?.id;
  const summary = useResource(can("attendance.view") && selected ? "/attendance/summary" : null, { employee_id: selected, month, revision });
  const refreshed = () => { setRevision((value) => value + 1); };
  if (!can("attendance.view")) return <p role="alert">You do not have permission to view attendance.</p>;
  const days = summary.data?.days || []; const padding = days.length ? (new Date(`${days[0].date}T12:00:00`).getDay() + 6) % 7 : 0;
  const rows = days.flatMap((day) => day.attendance ? [day.attendance] : []);
  return <div><PageHeader stackOnMobile title="Attendance" subtitle="Internal team attendance, in the configured business timezone." action={(selected || can("attendance.manage")) && <Button onClick={() => setCreating(true)}>Request Correction</Button>} />
    <div className="mb-5 grid gap-4 sm:grid-cols-2">{can("attendance.manage") && <SearchSelect label="Attendance employee" endpoint="/employees" value={employeeId} onChange={setEmployeeId} />}<label className="text-sm">Month<Input aria-label="Attendance month" type="month" value={month} onChange={(e) => { if (e.target.value) setMonth(e.target.value); }} /></label></div>
    {me.loading ? <p role="status">Loading your employee profile…</p> : me.error ? <p role="alert">{me.error}</p> : selected ? <AttendanceClock key={`${selected}:${revision}`} employeeId={selected} onChanged={refreshed} /> : <p className="mb-6 rounded-xl border border-border p-5 text-sm">{can("attendance.manage") ? "Choose an employee to view their attendance, or review corrections below." : "Ask an administrator to link an employee profile to your account."}</p>}
    <nav aria-label="Attendance views" className="mb-5 flex flex-wrap gap-2">{["calendar", "history", "corrections"].map((name) => <Button key={name} variant={tab === name ? "primary" : "ghost"} onClick={() => setTab(name)}>{humanize(name)}</Button>)}</nav>
    {tab === "corrections" ? <Corrections employeeId={employeeId || (can("attendance.manage") ? undefined : selected)} revision={revision} onChanged={refreshed} /> : selected && <ResourceState resource={summary}>{summary.data && <><h2 className="mb-3 font-semibold">{summary.data.employee_name} · {month}</h2><div className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-5">{Object.entries(summary.data.counts).map(([key, value]) => <div key={key} className="rounded-xl border border-border bg-surface p-3"><p className="text-xs text-ink-muted">{humanize(key)}</p><p className="text-xl font-semibold">{value}</p></div>)}<div className="rounded-xl border border-border bg-surface p-3"><p className="text-xs text-ink-muted">Working duration</p><p className="font-semibold">{durationLabel(summary.data.working_seconds)}</p></div></div>
      {tab === "calendar" ? <div className="grid grid-cols-7 gap-1 sm:gap-2">{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => <p key={day} className="py-2 text-center text-xs text-ink-muted">{day}</p>)}{Array.from({ length: padding }, (_, index) => <div key={`padding-${index}`} />)}{days.map((day) => <div key={day.date} className={`min-w-0 rounded-lg border border-border p-1.5 text-xs sm:p-3 ${["present", "late", "leave"].includes(day.status) ? "bg-accent-muted" : "bg-surface"}`} title={`${day.date}: ${humanize(day.status)}`}><p className="font-semibold">{Number(day.date.slice(-2))}</p><p className="mt-1 break-words text-[10px] text-ink-muted sm:text-xs">{humanize(day.status)}</p>{day.leave_id && <Link className="text-accent" to={`/leave/${day.leave_id}`}>Leave</Link>}</div>)}</div> : <DataTable rows={rows} columns={[{ key: "date", label: "Date" }, { key: "check_in", label: "Check-in", render: (row) => localDate(row.check_in) }, { key: "check_out", label: "Check-out", render: (row) => localDate(row.check_out) }, { key: "working_seconds", label: "Duration", render: (row) => durationLabel(row.working_seconds) }, { key: "status", label: "Status", render: (row) => humanize(row.status) }]} />}
      <p className="mt-4 text-xs text-ink-muted">Missing past workdays are shown as absent. Workdays follow attendance settings; this summary does not calculate payroll.</p>
    </>}</ResourceState>}
    {creating && <RecordForm title="Request Attendance Correction" fields={[...(can("attendance.manage") ? [employeeReference] : []), ...correctionFields]} initial={{ employee_id: selected }} extra={can("attendance.manage") ? {} : { employee_id: selected }} endpoint="/attendance/corrections" onClose={() => setCreating(false)} onSaved={() => { setCreating(false); setTab("corrections"); refreshed(); }} />}
  </div>;
}
