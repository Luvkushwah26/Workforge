import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Input } from "../components/Fields";
import { ConfirmAction, Pagination, RecordForm, ResourceState } from "../components/ResourceUI";

const fields = [{ key: "name", label: "Name", required: true, maxLength: 120 }, { key: "description", label: "Description", type: "textarea" }];
export default function Projects() {
  const { user, can } = useAuth(); const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState(""); const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState(null); const [removing, setRemoving] = useState(null);
  const resource = useResource("/projects/", { search, project_id: params.get("project_id") || undefined, offset, limit: 25 });
  const manager = ["admin", "manager"].includes(user.role);
  return <div><PageHeader title="Projects" subtitle="Work grouped by initiative." action={manager && can("projects.create") && <Button onClick={() => setEditing({})}>New Project</Button>} />
    <div className="mb-5 flex flex-wrap gap-3"><Input aria-label="Search projects" placeholder="Search projects…" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />{params.has("project_id") && <Button variant="secondary" onClick={() => { setParams({}); setOffset(0); }}>All projects</Button>}</div>
    <ResourceState resource={resource} empty="No projects match your search."><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{resource.data?.items.map((project) => <article key={project.id} className="rounded-xl border border-border bg-surface p-5"><h2 className="break-words font-semibold">{project.name}</h2><p className="my-3 line-clamp-3 break-words text-sm text-ink-muted">{project.description || "No description"}</p><div className="flex flex-wrap items-center gap-3">{can("tasks.view") && <Link className="text-sm text-accent" to={`/tasks?project_id=${project.id}`}>Open tasks</Link>}{manager && can("projects.edit") && <Button variant="secondary" onClick={() => setEditing(project)}>Edit</Button>}{user.role === "admin" && can("projects.delete") && <Button variant="ghost" onClick={() => setRemoving(project)}>Delete</Button>}</div></article>)}</div></ResourceState>
    <Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {editing && <RecordForm title={editing.id ? "Edit Project" : "New Project"} fields={fields} initial={editing} endpoint={editing.id ? `/projects/${editing.id}` : "/projects/"} method={editing.id ? "put" : "post"} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}
    {removing && <ConfirmAction title="Delete project" message={`Delete ${removing.name} and its tasks? Stored document recovery records are retained.`} endpoint={`/projects/${removing.id}`} method="delete" onClose={() => setRemoving(null)} onSaved={() => { setRemoving(null); resource.reload(); }} />}
  </div>;
}
