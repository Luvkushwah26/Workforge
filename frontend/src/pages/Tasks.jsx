import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Plus, Search, ListChecks } from "lucide-react";
import { listTasks, createTask } from "../services/tasks";
import { listProjects } from "../services/projects";
import { listCategories } from "../services/categories";
import { listUsers } from "../services/users";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import Modal from "../components/Modal";
import { Field, Input, Select, Textarea } from "../components/Fields";
import { PriorityEdge, PriorityBadge, StatusBadge } from "../components/Badges";
import Avatar from "../components/Avatar";
import { formatDate, isOverdue } from "../utils/format";

const EMPTY_TASK = {
  title: "",
  description: "",
  project_id: "",
  category_id: "",
  assigned_to: "",
  priority: "medium",
  status: "todo",
  deadline: "",
};

export default function Tasks() {
  const [searchParams, setSearchParams] = useSearchParams();

  const [tasks, setTasks] = useState([]);
  const [projects, setProjects] = useState([]);
  const [categories, setCategories] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchInput, setSearchInput] = useState(searchParams.get("search") || "");

  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState(EMPTY_TASK);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const filters = {
    project_id: searchParams.get("project_id") || "",
    category_id: searchParams.get("category_id") || "",
    status_filter: searchParams.get("status") || "",
    priority: searchParams.get("priority") || "",
    assigned_to: searchParams.get("assigned_to") || "",
    search: searchParams.get("search") || "",
  };

  function updateFilter(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    setSearchParams(next);
  }

  useEffect(() => {
    Promise.all([listProjects(), listCategories(), listUsers()]).then(
      ([p, c, u]) => {
        setProjects(p);
        setCategories(c);
        setUsers(u);
      }
    );
  }, []);

  useEffect(() => {
    setLoading(true);
    listTasks(filters)
      .then(setTasks)
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  // Debounce the free-text search so we don't fire a request on every keystroke.
  useEffect(() => {
    const timeout = setTimeout(() => {
      if (searchInput !== filters.search) updateFilter("search", searchInput);
    }, 350);
    return () => clearTimeout(timeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchInput]);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const payload = {
        ...form,
        category_id: form.category_id || null,
        assigned_to: form.assigned_to || null,
        deadline: form.deadline || null,
      };
      await createTask(payload);
      setShowCreate(false);
      setForm(EMPTY_TASK);
      listTasks(filters).then(setTasks);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not create task.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Tasks"
        subtitle="Search, filter, and track everything in flight."
        action={
          <Button onClick={() => setShowCreate(true)}>
            <Plus size={16} /> New Task
          </Button>
        }
      />

      <div className="mb-5 flex flex-wrap items-center gap-2">
        <div className="relative">
          <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint" />
          <input
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search title, project, assignee…"
            className="w-64 rounded-lg border border-border bg-surface py-2 pl-9 pr-3 text-sm text-ink placeholder:text-ink-faint focus:border-accent"
          />
        </div>

        <Select
          value={filters.project_id}
          onChange={(e) => updateFilter("project_id", e.target.value)}
          className="w-auto"
        >
          <option value="">All Projects</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </Select>

        <Select
          value={filters.category_id}
          onChange={(e) => updateFilter("category_id", e.target.value)}
          className="w-auto"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </Select>

        <Select
          value={filters.status_filter}
          onChange={(e) => updateFilter("status", e.target.value)}
          className="w-auto"
        >
          <option value="">All Statuses</option>
          <option value="todo">Todo</option>
          <option value="in_progress">In Progress</option>
          <option value="done">Done</option>
        </Select>

        <Select
          value={filters.priority}
          onChange={(e) => updateFilter("priority", e.target.value)}
          className="w-auto"
        >
          <option value="">All Priorities</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </Select>

        <Select
          value={filters.assigned_to}
          onChange={(e) => updateFilter("assigned_to", e.target.value)}
          className="w-auto"
        >
          <option value="">Everyone</option>
          {users.map((u) => (
            <option key={u.id} value={u.id}>{u.name}</option>
          ))}
        </Select>
      </div>

      {loading ? (
        <p className="text-ink-muted">Loading tasks…</p>
      ) : tasks.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border py-16 text-center">
          <ListChecks className="mx-auto mb-3 text-ink-faint" size={28} />
          <p className="text-sm text-ink-muted">No tasks match these filters.</p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-border bg-surface">
          <ul className="divide-y divide-border">
            {tasks.map((task) => (
              <li key={task.id}>
                <Link
                  to={`/tasks/${task.id}`}
                  className="flex items-center gap-3 px-4 py-3 transition hover:bg-surface-hover"
                >
                  <PriorityEdge priority={task.priority} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-ink">{task.title}</p>
                    <p className="truncate text-xs text-ink-muted">
                      {task.project?.name}
                      {task.category?.name ? ` · ${task.category.name}` : ""}
                    </p>
                  </div>
                  <PriorityBadge priority={task.priority} />
                  <StatusBadge status={task.status} />
                  <span
                    className={`hidden w-20 shrink-0 text-xs sm:block ${
                      isOverdue(task) ? "font-medium text-priority-high" : "text-ink-muted"
                    }`}
                  >
                    {task.deadline ? formatDate(task.deadline) : "No due date"}
                  </span>
                  <Avatar name={task.assignee?.name} size={26} />
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}

      {showCreate && (
        <Modal title="New Task" onClose={() => setShowCreate(false)}>
          <form onSubmit={handleCreate} className="space-y-4">
            {error && <p className="text-sm text-priority-high">{error}</p>}
            <Field label="Title">
              <Input
                autoFocus
                required
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
              />
            </Field>
            <Field label="Description">
              <Textarea
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
              />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Project">
                <Select
                  required
                  value={form.project_id}
                  onChange={(e) => setForm({ ...form, project_id: e.target.value })}
                >
                  <option value="" disabled>Select a project</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </Select>
              </Field>
              <Field label="Category">
                <Select
                  value={form.category_id}
                  onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                >
                  <option value="">None</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </Select>
              </Field>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Priority">
                <Select
                  value={form.priority}
                  onChange={(e) => setForm({ ...form, priority: e.target.value })}
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </Select>
              </Field>
              <Field label="Assign to">
                <Select
                  value={form.assigned_to}
                  onChange={(e) => setForm({ ...form, assigned_to: e.target.value })}
                >
                  <option value="">Unassigned</option>
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>{u.name}</option>
                  ))}
                </Select>
              </Field>
            </div>
            <Field label="Deadline">
              <Input
                type="date"
                value={form.deadline}
                onChange={(e) => setForm({ ...form, deadline: e.target.value })}
              />
            </Field>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? "Creating…" : "Create Task"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
