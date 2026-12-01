import { useState } from "react";
import { useResource } from "../hooks/useResource";
import { useAuth } from "../hooks/useAuth";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import Button from "./Button";
import Modal from "./Modal";
import { Field, Input } from "./Fields";
import { ResourceState } from "./ResourceUI";

const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
function PolicyForm({ initial, onClose, onSaved }) {
  const [value, setValue] = useState(initial); const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  async function save(event) { event.preventDefault(); setBusy(true); setError(""); try { await api.put("/attendance/policy", value); onSaved(); } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); } }
  return <Modal title="Attendance Policy" onClose={() => { if (!busy) onClose(); }}><form className="space-y-4" onSubmit={save}>{error && <p role="alert">{error}</p>}<fieldset disabled={busy} className="space-y-4"><label className="flex gap-2 text-sm"><input type="checkbox" checked={value.late_enabled} onChange={(e) => setValue({ ...value, late_enabled: e.target.checked })} /> Flag late check-ins</label><Field label="Work starts (business time)"><Input type="time" required value={value.work_start} onChange={(e) => setValue({ ...value, work_start: e.target.value })} /></Field><Field label="Grace minutes"><Input type="number" min="0" max="180" required value={value.grace_minutes} onChange={(e) => setValue({ ...value, grace_minutes: Number(e.target.value) })} /></Field><fieldset className="grid grid-cols-2 gap-2"><legend className="mb-2 text-sm font-medium">Work days</legend>{weekdays.map((day, index) => <label key={day} className="flex gap-2 text-sm"><input type="checkbox" checked={value.work_days.includes(index)} onChange={(e) => setValue({ ...value, work_days: e.target.checked ? [...value.work_days, index].sort() : value.work_days.filter((v) => v !== index) })} />{day}</label>)}</fieldset></fieldset><Button disabled={busy || !value.work_days.length}>{busy ? "Saving…" : "Save Policy"}</Button></form></Modal>;
}
export default function AttendanceSettings() {
  const { can } = useAuth();
  const resource = useResource("/attendance/policy"); const [editing, setEditing] = useState(false);
  return <section className="mt-8 rounded-xl border border-border bg-surface p-5"><h2 className="mb-4 font-semibold">Attendance Policy</h2><ResourceState resource={resource}>{resource.data && <><p className="mb-2 text-sm">Workdays: {resource.data.work_days.map((day) => weekdays[day]).join(", ")}</p><p className="mb-4 text-sm text-ink-muted">Late checks {resource.data.late_enabled ? `enabled after ${resource.data.work_start} plus ${resource.data.grace_minutes} minutes` : "disabled"}. Missing past workdays affect attendance summaries; recorded attendance history remains intact.</p>{can("attendance.manage") && <Button variant="secondary" onClick={() => setEditing(true)}>Edit Attendance Policy</Button>}</>}</ResourceState>{editing && <PolicyForm initial={resource.data} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); resource.reload(); }} />}</section>;
}
