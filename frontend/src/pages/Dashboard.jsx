import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import MetricGrid from "../components/MetricGrid";
import { PriorityEdge, StatusBadge } from "../components/Badges";
import { formatDate, formatDateTime } from "../utils/format";
import { entityUrl } from "../utils/entities";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";

export default function Dashboard() {
  const { user, can } = useAuth();
  const { data, loading, error, reload } = useResource("/dashboard/business");
  return <div><PageHeader title={`Welcome back, ${user?.name?.split(" ")[0]}`} subtitle="Your work and the business at a glance." />
    {loading && <p role="status">Loading your dashboard…</p>}
    {error && <div role="alert" className="flex flex-wrap items-center gap-3"><p>{error}</p><Button onClick={reload} variant="secondary">Retry dashboard</Button></div>}
    {data && !loading && !error && <>
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">{data.widgets.map((widget) => <section key={widget.key} className="min-w-0 rounded-xl border border-border bg-surface p-5"><h2 className="mb-4 font-display font-semibold"><Link to={widget.href} className="hover:text-accent">{widget.title} <span aria-hidden="true" className="text-accent">↗</span></Link></h2>{widget.error ? <div role="alert" className="space-y-2 text-sm"><p>{widget.error}</p><Button variant="secondary" onClick={reload}>Retry widgets</Button></div> : <MetricGrid metrics={widget.metrics} />}{widget.note && <p className="mt-3 text-xs text-ink-muted">{widget.note}</p>}</section>)}</div>
      {!data.widgets.length && <p className="py-8 text-ink-muted">Your workspace is ready. Available work will appear here as access is assigned.</p>}
      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        {can("tasks.view") && <section className="overflow-hidden rounded-xl border border-border bg-surface"><div className="flex justify-between border-b border-border px-5 py-4"><h2 className="font-display font-semibold">My Open Tasks</h2><Link className="text-sm text-accent" to={`/tasks?assigned_to=${user.id}`}>View all</Link></div>
          {!data.my_open_tasks.length ? <p className="p-6 text-sm text-ink-muted">No open tasks assigned to you.</p> : <ul className="divide-y divide-border">{data.my_open_tasks.map((task) => <li key={task.id}><Link to={`/tasks/${task.id}`} className="flex items-center gap-3 p-4 hover:bg-surface-hover"><PriorityEdge priority={task.priority} /><div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{task.title}</p><p className="text-xs text-ink-muted">Due {formatDate(task.deadline)}</p></div><StatusBadge status={task.status} /></Link></li>)}</ul>}
        </section>}
        <section className="rounded-xl border border-border bg-surface"><div className="flex justify-between border-b border-border px-5 py-4"><h2 className="font-display font-semibold">Recent Activity</h2><Link to="/activity" className="text-sm text-accent">View all</Link></div>
          {data.activity_error ? <p role="alert" className="p-6 text-sm">{data.activity_error} <button className="text-accent" onClick={reload}>Retry activity</button></p> : !data.recent_activity.length ? <p className="p-6 text-sm text-ink-muted">No activity yet.</p> : <ul className="divide-y divide-border">{data.recent_activity.map((item) => <li key={item.id} className="px-5 py-3"><Link className="break-words text-sm hover:text-accent" to={entityUrl(item.entity_type, item.entity_id)}>{item.title}</Link><p className="text-xs text-ink-muted">{item.action.replaceAll("_", " ").replaceAll(".", " ")} · {formatDateTime(item.created_at)}</p></li>)}</ul>}
        </section>
      </div>
    </>}
  </div>;
}
