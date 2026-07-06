import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { listTasks } from "../services/tasks";
import PageHeader from "../components/PageHeader";
import Avatar from "../components/Avatar";
import { PriorityEdge, StatusBadge } from "../components/Badges";
import { formatDate, formatDateTime } from "../utils/format";

export default function Profile() {
  const { user } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listTasks({ assigned_to: user.id })
      .then(setTasks)
      .finally(() => setLoading(false));
  }, [user.id]);

  const openTasks = tasks.filter((t) => t.status !== "done");
  const completedTasks = tasks.filter((t) => t.status === "done");
  const recentActivity = [...tasks]
    .sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at))
    .slice(0, 5);

  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="Profile" />

      <div className="mb-6 flex items-center gap-4 rounded-xl border border-border bg-surface p-6">
        <Avatar name={user.name} size={56} />
        <div>
          <h2 className="font-display text-lg font-semibold text-ink">{user.name}</h2>
          <p className="text-sm text-ink-muted">
            @{user.username} · {user.email}
          </p>
          <span className="mt-1 inline-block rounded-full bg-surface-hover px-2.5 py-0.5 text-xs font-medium capitalize text-ink-muted">
            {user.role}
          </span>
        </div>
      </div>

      {loading ? (
        <p className="text-ink-muted">Loading activity…</p>
      ) : (
        <div className="space-y-5">
          <Section title={`Assigned Tasks (${openTasks.length})`}>
            {openTasks.length === 0 ? (
              <EmptyRow text="Nothing assigned to you right now." />
            ) : (
              openTasks.map((task) => <TaskRow key={task.id} task={task} />)
            )}
          </Section>

          <Section title={`Completed Tasks (${completedTasks.length})`}>
            {completedTasks.length === 0 ? (
              <EmptyRow text="No completed tasks yet." />
            ) : (
              completedTasks.slice(0, 8).map((task) => <TaskRow key={task.id} task={task} />)
            )}
          </Section>

          <Section title="Recent Activity">
            {recentActivity.length === 0 ? (
              <EmptyRow text="No recent activity." />
            ) : (
              <ul className="divide-y divide-border">
                {recentActivity.map((task) => (
                  <li key={task.id} className="px-5 py-3">
                    <Link to={`/tasks/${task.id}`} className="text-sm text-ink hover:text-accent">
                      {task.title}
                    </Link>
                    <p className="text-xs text-ink-muted">updated {formatDateTime(task.updated_at)}</p>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        </div>
      )}
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div className="overflow-hidden rounded-xl border border-border bg-surface">
      <div className="border-b border-border px-5 py-3.5">
        <h2 className="font-display text-sm font-semibold text-ink">{title}</h2>
      </div>
      {Array.isArray(children) ? <ul className="divide-y divide-border">{children}</ul> : children}
    </div>
  );
}

function TaskRow({ task }) {
  return (
    <li>
      <Link to={`/tasks/${task.id}`} className="flex items-center gap-3 px-5 py-3 transition hover:bg-surface-hover">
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
  );
}

function EmptyRow({ text }) {
  return <p className="px-5 py-6 text-center text-sm text-ink-muted">{text}</p>;
}
