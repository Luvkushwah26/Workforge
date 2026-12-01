import { useState } from "react";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import { localDate } from "../utils/resourceFormat";
import { durationLabel } from "../utils/teamFields";
import Button from "./Button";
import { ResourceState } from "./ResourceUI";

export default function AttendanceClock({ employeeId, onChanged }) {
  const resource = useResource("/attendance/current", { employee_id: employeeId || undefined });
  const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  async function clock(action) {
    setBusy(true); setError("");
    try { await api.post(`/attendance/${action}`, { employee_id: employeeId ? Number(employeeId) : null }); resource.reload(); onChanged?.(); }
    catch (err) { setError(errorMessage(err)); resource.reload(); }
    finally { setBusy(false); }
  }
  const row = resource.data; const opened = row?.open_session;
  return <section className="mb-6 rounded-xl border border-border bg-surface p-5"><h2 className="mb-3 font-semibold">Today's attendance</h2>{error && <p role="alert" className="mb-3 text-priority-high">{error}</p>}<ResourceState resource={resource}>{row && <>
    <p className="mb-3 text-sm text-ink-muted">{row.business_date} · {row.timezone}</p>
    {opened ? <p className="mb-4 text-sm">Checked in {localDate(opened.check_in)} · {durationLabel(opened.working_seconds)} as of the last refresh</p> : row.today ? <p className="mb-4 text-sm">Today's entry is {row.today.status}. {row.today.check_out ? `Checked out ${localDate(row.today.check_out)} · ${durationLabel(row.today.working_seconds)}` : "Request a correction to change this record."}</p> : <p className="mb-4 text-sm">No check-in recorded today.</p>}
    <div className="flex flex-wrap gap-3"><Button disabled={busy || !row.can_check_in} onClick={() => clock("check-in")}>Check In</Button><Button disabled={busy || !opened} onClick={() => clock("check-out")}>Check Out</Button><Button disabled={busy} variant="ghost" onClick={resource.reload}>Refresh attendance</Button></div>
  </>}</ResourceState></section>;
}
