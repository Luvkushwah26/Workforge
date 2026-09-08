import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { pagedTasks, updateTask } from "../services/tasks";
import { errorMessage } from "../utils/errors";
import { PriorityBadge } from "./Badges";
import Button from "./Button";

const statuses = { todo: "To do", in_progress: "In progress", done: "Done" };

export default function TaskBoard({ filters, refreshKey }) {
  const [version, setVersion] = useState(0);
  const [error, setError] = useState("");
  async function move(id, status) {
    try { await updateTask(id, { status }); setVersion((v) => v + 1); setError(""); }
    catch (err) { setError(errorMessage(err)); }
  }
  return <>{error && <p role="alert" className="mb-4 text-priority-high">{error}</p>}<div className="grid gap-4 lg:grid-cols-3">{Object.entries(statuses).map(([status, title]) => <Column key={status} status={status} title={title} filters={filters} version={`${version}-${refreshKey}`} onMove={move} />)}</div></>;
}

function Column({ status, title, filters, version, onMove }) {
  const [data, setData] = useState(null);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState("");
  const query = JSON.stringify({ ...filters, status_filter: status, offset, limit: 25 });
  useEffect(() => {
    let active = true;
    pagedTasks(JSON.parse(query)).then((result) => { if (active) setData(result); }).catch((err) => { if (active) setError(errorMessage(err)); });
    return () => { active = false; };
  }, [query, version]);
  return <section className="min-h-64 rounded-xl border border-border bg-surface p-4" onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); const id = Number(event.dataTransfer.getData("text/plain")); if (Number.isInteger(id) && id > 0) onMove(id, status); }}>
    <h2 className="mb-4 font-semibold">{title} <span className="text-ink-muted">{data?.total ?? ""}</span></h2>
    {error && <p role="alert">{error}</p>}
    {!data ? <p>Loading tasks…</p> : <><ul className="space-y-3">{data.items.map((task) => <li draggable onDragStart={(event) => event.dataTransfer.setData("text/plain", String(task.id))} key={task.id} className="space-y-3 rounded-lg border border-border bg-bg p-3">
      <Link to={`/tasks/${task.id}`} className="font-medium hover:text-accent">{task.title}</Link><p className="text-xs text-ink-muted">{task.project?.name} · {task.assignee?.name || "Unassigned"}</p><PriorityBadge priority={task.priority} />
      <select aria-label={`Status for ${task.title}`} className="w-full rounded border border-border bg-surface p-1 text-xs" value={status} onChange={(e) => onMove(task.id, e.target.value)}>{Object.entries(statuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
    </li>)}</ul>{!data.items.length && <p className="py-8 text-sm text-ink-muted">No tasks in this column.</p>}
      <div className="mt-4 flex justify-between"><Button variant="ghost" disabled={!offset} onClick={() => setOffset(offset - 25)}>Previous</Button><Button variant="ghost" disabled={offset + 25 >= data.total} onClick={() => setOffset(offset + 25)}>Next</Button></div></>}
  </section>;
}
