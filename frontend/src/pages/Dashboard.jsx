import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ListTodo, Clock, CheckCircle2, AlertTriangle } from "lucide-react";
import { getDashboard } from "../services/dashboard";
import PageHeader from "../components/PageHeader";
import StatCard from "../components/StatCard";
import { PriorityEdge, StatusBadge } from "../components/Badges";
import { formatDate, formatDateTime } from "../utils/format";
import { useAuth } from "../hooks/useAuth";

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboard()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <p className="text-ink-muted">Loading your dashboard…</p>;
  }

  const { stats, my_open_tasks, recent_activity } = data;

  return (
    <div>
      <PageHeader title={`Welcome back, ${user?.name?.split(" ")[0]}`} subtitle="Here's where things stand today." />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="My Tasks" value={stats.my_tasks} icon={ListTodo} accent="#5B9FE8" />
        <StatCard label="Pending" value={stats.pending_tasks} icon={Clock} accent="#D9A441" />
        <StatCard label="Completed" value={stats.completed_tasks} icon={CheckCircle2} accent="#34C795" />
        <StatCard label="Overdue" value={stats.overdue_tasks} icon={AlertTriangle} accent="#EF5B5B" />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-5">
        <div className="rounded-xl border border-border bg-surface lg:col-span-3">
          <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
            <h2 className="font-display text-sm font-semibold text-ink">My Open Tasks</h2>
            <Link to="/tasks" className="text-xs font-medium text-accent hover:text-accent-hover">
              View all
            </Link>
          </div>
          {my_open_tasks.length === 0 ? (
            <p className="px-5 py-8 text-center text-sm text-ink-muted">
              Nothing on your plate right now. Enjoy it.
            </p>
          ) : (
            <ul className="divide-y divide-border">
              {my_open_tasks.map((task) => (
                <li key={task.id}>
                  <Link
                    to={`/tasks/${task.id}`}
                    className="flex items-center gap-3 px-5 py-3 transition hover:bg-surface-hover"
                  >
                    <PriorityEdge priority={task.priority} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-ink">{task.title}</p>
                      <p className="truncate text-xs text-ink-muted">
                        {task.project?.name} · Due {formatDate(task.deadline)}
                      </p>
                    </div>
                    <StatusBadge status={task.status} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-border bg-surface lg:col-span-2">
          <div className="border-b border-border px-5 py-3.5">
            <h2 className="font-display text-sm font-semibold text-ink">Recent Activity</h2>
          </div>
          {recent_activity.length === 0 ? (
            <p className="px-5 py-8 text-center text-sm text-ink-muted">No activity yet.</p>
          ) : (
            <ul className="divide-y divide-border">
              {recent_activity.map((item) => (
                <li key={item.event_id || item.id} className="px-5 py-3">
                  <Link to={`/tasks/${item.id}`} className="text-sm text-ink hover:text-accent">
                    {item.title}
                  </Link>
                  <p className="text-xs text-ink-muted">
                    <span className="capitalize">{(item.action || item.status).replaceAll("_", " ").replaceAll(".", " ")}</span> ·{" "}
                    {formatDateTime(item.updated_at)}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
