import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Plus, Search, ListChecks } from "lucide-react";
import { pagedTasks } from "../services/tasks";
import { listCategories } from "../services/categories";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import Modal from "../components/Modal";
import MultiTaskComposer from "../components/MultiTaskComposer";
import TaskBoard from "../components/TaskBoard";
import { useAuth } from "../hooks/useAuth";
import { errorMessage } from "../utils/errors";
import api from "../services/api";
import { Select } from "../components/Fields";
import { SearchSelect } from "../components/ResourceUI";
import { PriorityEdge, PriorityBadge, StatusBadge } from "../components/Badges";
import Avatar from "../components/Avatar";
import { formatDate, isOverdue } from "../utils/format";

export default function Tasks() {
  const { can } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const [tasks, setTasks] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchInput, setSearchInput] = useState(searchParams.get("search") || "");

  const [showCreate, setShowCreate] = useState(false);
  const [error, setError] = useState("");
  const [templates, setTemplates] = useState([]);
  const [savedFilters, setSavedFilters] = useState([]);
  const [selected, setSelected] = useState([]);
  const [total, setTotal] = useState(0);
  const [view, setView] = useState("list");
  const [refreshKey, setRefreshKey] = useState(0);
  const [busy, setBusy] = useState(false);
  const offset = Math.max(0, Number(searchParams.get("offset")) || 0);

  const filters = {
    project_id: searchParams.get("project_id") || "",
    category_id: searchParams.get("category_id") || "",
    client_id: searchParams.get("client_id") || "",
    status_filter: searchParams.get("status") || "",
    priority: searchParams.get("priority") || "",
    assigned_to: searchParams.get("assigned_to") || "",
    search: searchParams.get("search") || "",
    tag: searchParams.get("tag") || "",
  };

  function updateFilter(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "offset") next.delete("offset");
    setSearchParams(next);
  }

  useEffect(() => {
    api.get("/task-templates").then(({ data }) => setTemplates(data)).catch(() => {});
    api.get("/task-filters").then(({ data }) => setSavedFilters(data)).catch(() => {});
    listCategories().then(setCategories).catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(() => {
    setLoading(true);
    setSelected([]);
    let active = true;
    pagedTasks({ ...filters, offset, limit: 25 })
      .then((data) => { if (active) { setTasks(data.items); setTotal(data.total); } })
      .catch(() => setError("Could not load tasks. Please refresh."))
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams, refreshKey]);

  async function bulkChange(field, value) {
    if (!value && !["assigned_to", "category_id"].includes(field)) return;
    setBusy(true); setError("");
    try {
      await api.patch("/tasks/bulk", { ids: selected, [field]: ["assigned_to", "category_id"].includes(field) ? (value ? Number(value) : null) : value });
      setRefreshKey((v) => v + 1);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function saveFilter() {
    const name = window.prompt("Name this task filter");
    if (!name?.trim()) return;
    try {
      const values = Object.fromEntries([...searchParams].filter(([key]) => key !== "offset"));
      await api.post("/task-filters", { name: name.trim(), filters: values });
      setSavedFilters((await api.get("/task-filters")).data);
    } catch (err) { setError(errorMessage(err)); }
  }

  // Debounce the free-text search so we don't fire a request on every keystroke.
  useEffect(() => {
    const timeout = setTimeout(() => {
      if (searchInput !== filters.search) updateFilter("search", searchInput);
    }, 350);
    return () => clearTimeout(timeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchInput]);

  return (
    <div>
      <PageHeader
        title="Tasks"
        subtitle="Search, filter, and track everything in flight."
        action={
          can("tasks.create") && <Button onClick={() => setShowCreate(true)}>
            <Plus size={16} /> New Task
          </Button>
        }
      />

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <Button variant={view === "list" ? "primary" : "secondary"} onClick={() => setView("list")}>List</Button>
        <Button variant={view === "board" ? "primary" : "secondary"} onClick={() => setView("board")}>Kanban</Button>
        <Button variant="secondary" onClick={saveFilter}>Save filter</Button><Link className="text-sm text-accent" to="/settings?section=tasks">Manage templates</Link>
        <select aria-label="Saved filters" className="rounded-lg border border-border bg-surface p-2 text-sm" value="" onChange={(e) => { const filter = savedFilters.find((f) => f.id === Number(e.target.value)); if (filter) { setSearchParams(filter.filters); setSearchInput(filter.filters.search || ""); } }}><option value="">Saved filters</option>{savedFilters.map((filter) => <option key={filter.id} value={filter.id}>{filter.name}</option>)}</select>
        {savedFilters.length > 0 && <select aria-label="Remove saved filter" value="" className="rounded-lg border border-border bg-surface p-2 text-sm" onChange={async (e) => { const id = Number(e.target.value); const filter = savedFilters.find((row) => row.id === id); if (!filter || !window.confirm(`Remove saved filter ${filter.name}?`)) return; try { await api.delete(`/task-filters/${id}`); setSavedFilters(savedFilters.filter((row) => row.id !== id)); } catch (err) { setError(errorMessage(err)); } }}><option value="">Remove saved filter…</option>{savedFilters.map((row) => <option key={row.id} value={row.id}>{row.name}</option>)}</select>}
      </div>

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

        <SearchSelect label="Project filter" endpoint="/projects/" value={filters.project_id} onChange={(value) => updateFilter("project_id", value)} />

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

        <SearchSelect label="Assignee filter" endpoint="/directory/users" value={filters.assigned_to} onChange={(value) => updateFilter("assigned_to", value)} />
        <input aria-label="Tag filter" className="rounded-lg border border-border bg-surface p-2 text-sm" placeholder="Exact tag" maxLength={50} value={filters.tag} onChange={(e) => updateFilter("tag", e.target.value)} />
      </div>

      {error && <p role="alert" className="mb-4 text-priority-high">{error}</p>}
      {can("clients.view") && <div className="mb-5 max-w-sm"><SearchSelect label="Client filter" endpoint="/clients" value={filters.client_id} onChange={(value) => updateFilter("client_id", value)} /></div>}
      {view === "list" && selected.length > 0 && <div className="mb-4 flex flex-wrap items-center gap-3 rounded-lg border border-border bg-surface p-3"><span className="text-sm">{selected.length} selected</span>
        <select aria-label="Bulk status" disabled={busy} value="" onChange={(e) => bulkChange("status", e.target.value)} className="rounded border bg-bg p-2"><option value="">Change status</option>{["todo", "in_progress", "done"].map((v) => <option key={v} value={v}>{v.replace("_", " ")}</option>)}</select>
        <select aria-label="Bulk priority" disabled={busy} value="" onChange={(e) => bulkChange("priority", e.target.value)} className="rounded border bg-bg p-2"><option value="">Change priority</option>{["low", "medium", "high"].map((v) => <option key={v}>{v}</option>)}</select>
        {can("tasks.assign") && <><SearchSelect label="Bulk assignee" endpoint="/directory/users" disabled={busy} value="" onChange={(value) => bulkChange("assigned_to", value)} /><Button variant="secondary" disabled={busy} onClick={() => bulkChange("assigned_to", "")}>Unassign</Button></>}
        <select aria-label="Bulk category" disabled={busy} value="choose" onChange={(e) => bulkChange("category_id", e.target.value)} className="rounded border bg-bg p-2"><option value="choose" disabled>Change category</option><option value="">None</option>{categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
      </div>}
      {view === "board" ? <TaskBoard filters={filters} refreshKey={refreshKey} /> : loading ? (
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
              <li key={task.id} className="flex items-center">
                {can("tasks.edit") && <input aria-label={`Select ${task.title}`} type="checkbox" className="ml-4" checked={selected.includes(task.id)} onChange={(e) => setSelected(e.target.checked ? [...selected, task.id] : selected.filter((id) => id !== task.id))} />}
                <Link
                  to={`/tasks/${task.id}`}
                  className="flex min-w-0 flex-1 items-center gap-3 px-4 py-3 transition hover:bg-surface-hover"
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

      {view === "list" && <div className="mt-4 flex items-center gap-3"><Button variant="secondary" disabled={!offset} onClick={() => updateFilter("offset", String(Math.max(0, offset - 25)))}>Previous</Button><span className="text-sm text-ink-muted">{total ? offset + 1 : 0}–{Math.min(offset + 25, total)} of {total}</span><Button variant="secondary" disabled={offset + 25 >= total} onClick={() => updateFilter("offset", String(offset + 25))}>Next</Button></div>}

      {showCreate && (
        <Modal title="New Tasks" width="max-w-3xl" onClose={() => setShowCreate(false)}>
          <MultiTaskComposer searchable categories={categories} templates={templates} allowAssign={can("tasks.assign")}
            allowClient={can("clients.view")} defaultClient={filters.client_id}
            onCancel={() => setShowCreate(false)} onCreated={() => { setShowCreate(false); setRefreshKey((v) => v + 1); }} />
        </Modal>
      )}
    </div>
  );
}
