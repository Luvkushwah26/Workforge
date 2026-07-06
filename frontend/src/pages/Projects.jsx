import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, FolderKanban, Trash2 } from "lucide-react";
import { listProjects, createProject, deleteProject } from "../services/projects";
import { useAuth } from "../hooks/useAuth";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import Modal from "../components/Modal";
import { Field, Input, Textarea } from "../components/Fields";
import { formatDate } from "../utils/format";

export default function Projects() {
  const { user } = useAuth();
  const canManage = user?.role === "admin" || user?.role === "manager";

  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", description: "" });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  function refresh() {
    return listProjects().then(setProjects);
  }

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await createProject(form);
      setShowCreate(false);
      setForm({ name: "", description: "" });
      await refresh();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not create project.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    if (!confirm("Delete this project? Its tasks will be deleted too.")) return;
    await deleteProject(id);
    refresh();
  }

  return (
    <div>
      <PageHeader
        title="Projects"
        subtitle="Everything your team is working on, grouped by initiative."
        action={
          canManage && (
            <Button onClick={() => setShowCreate(true)}>
              <Plus size={16} /> New Project
            </Button>
          )
        }
      />

      {loading ? (
        <p className="text-ink-muted">Loading projects…</p>
      ) : projects.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border py-16 text-center">
          <FolderKanban className="mx-auto mb-3 text-ink-faint" size={28} />
          <p className="text-sm text-ink-muted">No projects yet. Create the first one to get started.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((project) => (
            <div
              key={project.id}
              className="group relative rounded-xl border border-border bg-surface p-5 transition hover:border-accent/40"
            >
              <Link to={`/tasks?project_id=${project.id}`} className="block">
                <h3 className="font-display font-semibold text-ink">{project.name}</h3>
                <p className="mt-1 line-clamp-2 text-sm text-ink-muted">
                  {project.description || "No description"}
                </p>
                <p className="mt-3 text-xs text-ink-faint">Created {formatDate(project.created_at)}</p>
              </Link>
              {user?.role === "admin" && (
                <button
                  onClick={() => handleDelete(project.id)}
                  className="absolute right-4 top-4 rounded-md p-1 text-ink-faint opacity-0 transition hover:bg-surface-hover hover:text-priority-high group-hover:opacity-100"
                  aria-label={`Delete ${project.name}`}
                >
                  <Trash2 size={15} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {showCreate && (
        <Modal title="New Project" onClose={() => setShowCreate(false)}>
          <form onSubmit={handleCreate} className="space-y-4">
            {error && <p className="text-sm text-priority-high">{error}</p>}
            <Field label="Name">
              <Input
                autoFocus
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Website Relaunch"
              />
            </Field>
            <Field label="Description">
              <Textarea
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="What's this project about?"
              />
            </Field>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? "Creating…" : "Create Project"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
