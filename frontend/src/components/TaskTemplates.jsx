import { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import Button from "./Button";
import Modal from "./Modal";
import MultiTaskComposer from "./MultiTaskComposer";
import { Field, Input } from "./Fields";
import { ConfirmAction, ResourceState } from "./ResourceUI";

export default function TaskTemplates() {
  const { user, can } = useAuth();
  const [search, setSearch] = useState(""); const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState(null); const [name, setName] = useState(""); const [removing, setRemoving] = useState(null);
  const resource = useResource("/task-templates", { search, offset, limit: 25 });
  const edit = (row) => { setEditing(row); setName(row.name || ""); };
  return <section className="mt-5 space-y-4"><div className="flex items-center justify-between gap-3"><h2 className="font-semibold">Task templates</h2>{can("tasks.create") && <Button onClick={() => edit({})}>New template</Button>}</div>
    <p className="text-sm text-ink-muted">Templates create independent tasks. A project can be chosen when applying a template. Changing or removing a template leaves existing tasks intact.</p>
    <Input aria-label="Search templates" value={search} placeholder="Search templates…" onChange={(e) => { setSearch(e.target.value); setOffset(0); }} />
    <ResourceState resource={resource} empty="No templates found."><ul className="space-y-3">{resource.data?.items.map((row) => <li key={row.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-surface p-4"><span>{row.name} · {row.tasks.length} tasks</span>{can("tasks.create") && (row.created_by === user.id || can("settings.manage")) && <div className="flex gap-2"><Button variant="secondary" onClick={() => edit(row)}>Edit</Button><Button variant="ghost" onClick={() => setRemoving(row)}>Remove</Button></div>}</li>)}</ul></ResourceState>
    <div className="flex gap-3"><Button variant="secondary" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - 25))}>Previous templates</Button><Button variant="secondary" disabled={resource.data?.items.length !== 25} onClick={() => setOffset(offset + 25)}>More templates</Button></div>
    {editing && <Modal title={editing.id ? "Edit template" : "New template"} width="max-w-3xl" onClose={() => setEditing(null)}><MultiTaskComposer searchable templateMode initialRows={editing.tasks} allowAssign={can("tasks.assign")} allowClient={can("clients.view")} header={<Field label="Template name"><Input required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} /></Field>} onSubmitRows={(tasks) => api[editing.id ? "put" : "post"](editing.id ? `/task-templates/${editing.id}` : "/task-templates", { name, tasks })} onCancel={() => setEditing(null)} onCreated={() => { setEditing(null); resource.reload(); }} /></Modal>}
    {removing && <ConfirmAction title="Remove template" message={`Remove ${removing.name}? Tasks already created from it remain unchanged.`} endpoint={`/task-templates/${removing.id}`} method="delete" onClose={() => setRemoving(null)} onSaved={() => { setRemoving(null); resource.reload(); }} />}
  </section>;
}
