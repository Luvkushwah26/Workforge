import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import Button from "./Button";
import { Input, Select, Field } from "./Fields";

export default function TaskExtensions({ task }) {
  const { user, can } = useAuth();
  const editable = can("tasks.edit") && (can("tasks.manage") || task.created_by === user.id || task.assigned_to === user.id);
  const [data, setData] = useState(null);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [dependency, setDependency] = useState("");
  const [tags, setTags] = useState("");
  const [rule, setRule] = useState({ frequency: "weekly", interval: 1, next_at: "", enabled: true });
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => {
    const [details, activity] = await Promise.all([api.get(`/tasks/${task.id}/details`), api.get("/activity", { params: { entity_type: "task", entity_id: task.id, limit: 25 } })]);
    setData(details.data); setEvents(activity.data.items); setTags(details.data.tags.map((t) => t.name).join(", "));
    if (details.data.recurrence) { const r = details.data.recurrence; const date = new Date(r.next_at); const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16); setRule({ frequency: r.frequency, interval: r.interval, next_at: local, enabled: r.enabled }); }
  }, [task.id]);
  useEffect(() => { refresh().catch((e) => setError(errorMessage(e))); }, [refresh]);
  async function mutate(method, path, payload) {
    setBusy(true); setError("");
    try { await api[method](path, payload); await refresh(); }
    catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }
  const saveChecklist = (items) => mutate("put", `/tasks/${task.id}/checklist`, { items: items.map(({ title, completed }) => ({ title, completed })) });
  if (!data) return <section className="mt-5 rounded-xl border border-border p-6">{error ? <p role="alert">{error}</p> : "Loading task details…"}</section>;
  return <section className="mt-5 space-y-6 rounded-xl border border-border bg-surface p-6">
    {error && <p role="alert" className="text-priority-high">{error}</p>}
    <div className="flex justify-between"><h2 className="font-semibold">Checklist · {data.progress.completed}/{data.progress.total}</h2><Button variant="secondary" disabled={busy} onClick={() => mutate("put", `/tasks/${task.id}/watch?enabled=${!data.watchers.includes(user.id)}`)}>{data.watchers.includes(user.id) ? "Unfollow task" : "Follow task"}</Button></div>
    <progress className="w-full accent-accent" max={data.progress.total || 1} value={data.progress.completed} aria-label="Checklist progress" />
    <ul className="space-y-2">{data.checklist.map((item, index) => <li key={item.id} className="flex items-center gap-2">
      <input aria-label={`Complete ${item.title}`} type="checkbox" disabled={busy || !editable} checked={item.completed} onChange={(e) => saveChecklist(data.checklist.map((i) => i.id === item.id ? { ...i, completed: e.target.checked } : i))} /><span className="flex-1">{item.title}</span>
      {editable && <><Button variant="ghost" disabled={busy || index === 0} onClick={() => { const items = [...data.checklist]; [items[index - 1], items[index]] = [items[index], items[index - 1]]; saveChecklist(items); }}>Up</Button><Button variant="ghost" disabled={busy} onClick={() => saveChecklist(data.checklist.filter((i) => i.id !== item.id))}>Remove</Button></>}
    </li>)}</ul>
    {editable && <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); saveChecklist([...data.checklist, { title, completed: false }]); setTitle(""); }}><Input aria-label="New checklist item" required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} /><Button disabled={busy}>Add item</Button></form>}
    <div><h2 className="mb-3 font-semibold">Depends on</h2>{!data.dependencies.length && <p className="text-sm text-ink-muted">No dependencies.</p>}{data.dependencies.map((item) => <div className="flex justify-between" key={item.id}><Link className="text-accent" to={`/tasks/${item.id}`}>{item.title}</Link>{editable && <Button variant="ghost" disabled={busy} onClick={() => mutate("delete", `/tasks/${task.id}/dependencies/${item.id}`)}>Remove</Button>}</div>)}
      {editable && <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); mutate("post", `/tasks/${task.id}/dependencies`, { depends_on_id: Number(dependency) }); }}><Input aria-label="Dependency task ID" placeholder="Task ID" type="number" min={1} required value={dependency} onChange={(e) => setDependency(e.target.value)} /><Button disabled={busy}>Add dependency</Button></form>}
    </div>
    <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); mutate("put", `/tasks/${task.id}/tags`, { names: tags.split(",").map((v) => v.trim()).filter(Boolean) }); }}><Field label="Tags (comma separated)"><Input disabled={!editable} value={tags} onChange={(e) => setTags(e.target.value)} /></Field>{editable && <Button disabled={busy}>Save tags</Button>}</form>
    {editable && <form className="space-y-3 border-t border-border pt-5" onSubmit={(e) => { e.preventDefault(); mutate("put", `/tasks/${task.id}/recurrence`, { ...rule, interval: Number(rule.interval), next_at: new Date(rule.next_at).toISOString() }); }}><h2 className="font-semibold">Recurrence</h2><div className="grid gap-3 sm:grid-cols-3"><Field label="Frequency"><Select value={rule.frequency} onChange={(e) => setRule({ ...rule, frequency: e.target.value })}>{["daily", "weekly", "monthly", "custom"].map((v) => <option key={v}>{v}</option>)}</Select></Field><Field label="Interval"><Input type="number" min={1} max={365} required value={rule.interval} onChange={(e) => setRule({ ...rule, interval: e.target.value })} /></Field><Field label="Next occurrence"><Input type="datetime-local" required value={rule.next_at} onChange={(e) => setRule({ ...rule, next_at: e.target.value })} /></Field></div><label className="flex gap-2 text-sm"><input type="checkbox" checked={rule.enabled} onChange={(e) => setRule({ ...rule, enabled: e.target.checked })} /> Enabled</label><Button disabled={busy}>Save recurrence</Button></form>}
    <div><h2 className="mb-3 font-semibold">Activity</h2><ul className="space-y-2">{events.map((event) => <li key={event.id} className="text-sm text-ink-muted">{event.action} · {new Date(event.created_at).toLocaleString()}</li>)}</ul>{!events.length && <p className="text-sm text-ink-muted">No recorded activity yet.</p>}</div>
  </section>;
}
