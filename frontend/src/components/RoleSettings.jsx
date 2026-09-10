import { useState } from "react";
import { useResource } from "../hooks/useResource";
import api from "../services/api";
import { errorMessage } from "../utils/errors";
import { humanize } from "../utils/resourceFormat";
import { ResourceState, SearchSelect } from "./ResourceUI";
import { Field, Input, Textarea } from "./Fields";
import Button from "./Button";
import Modal from "./Modal";

function RoleEditor({ role, permissions, onClose, onSaved }) {
  const [values, setValues] = useState(role || { name: "", description: "", permissions: [] });
  const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const groups = [...new Set(permissions.map((code) => code.split(".")[0]))];
  async function save(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const payload = { name: values.name, description: values.description, permissions: values.permissions };
      if (role) await api.put(`/roles/${role.id}`, payload); else await api.post("/roles", payload);
      window.dispatchEvent(new Event("workforge-permissions-changed")); onSaved();
    } catch (failure) { setError(errorMessage(failure)); } finally { setBusy(false); }
  }
  return <Modal title={role ? "Edit Role" : "New Role"} width="max-w-3xl" onClose={() => { if (!busy) onClose(); }}><form onSubmit={save} className="space-y-4">{error && <p role="alert">{error}</p>}<fieldset disabled={busy} className="space-y-4"><Field label="Role name"><Input value={values.name} required pattern="[a-z][a-z0-9_-]*" maxLength={80} onChange={(event) => setValues({ ...values, name: event.target.value })} /></Field><Field label="Role description"><Textarea value={values.description} maxLength={255} onChange={(event) => setValues({ ...values, description: event.target.value })} /></Field><p className="text-sm text-ink-muted">Additional roles grant permissions alongside each user's fixed compatibility role. Removing an additional permission does not remove a permission their default role already grants.</p><div className="grid gap-4 sm:grid-cols-2">{groups.map((group) => <fieldset key={group} className="rounded-lg border border-border p-3"><legend className="px-1 text-sm font-semibold">{humanize(group)}</legend>{permissions.filter((code) => code.startsWith(`${group}.`)).map((code) => <label className="my-2 flex items-start gap-2 text-sm" key={code}><input type="checkbox" checked={values.permissions.includes(code)} onChange={(event) => setValues({ ...values, permissions: event.target.checked ? [...values.permissions, code] : values.permissions.filter((item) => item !== code) })} />{code}</label>)}</fieldset>)}</div></fieldset><Button disabled={busy}>{busy ? "Saving…" : "Save Role"}</Button></form></Modal>;
}

function Assignments({ userId, roles }) {
  const resource = useResource(`/users/${userId}/roles`);
  const [selected, setSelected] = useState(null); const [busy, setBusy] = useState(false); const [error, setError] = useState(""); const [saved, setSaved] = useState(false);
  const ids = selected || resource.data?.role_ids || [];
  async function save() { setBusy(true); setError(""); setSaved(false); try { await api.put(`/users/${userId}/roles`, { role_ids: ids }); window.dispatchEvent(new Event("workforge-permissions-changed")); resource.reload(); setSaved(true); } catch (failure) { setError(errorMessage(failure)); } finally { setBusy(false); } }
  return <ResourceState resource={resource}>{resource.data && <div className="mt-5 space-y-4"><p className="text-sm">{resource.data.name} · Default role: {humanize(resource.data.legacy_role)}</p>{error && <p role="alert">{error}</p>}{saved && <p role="status">Role assignments saved. Server permissions take effect immediately.</p>}<fieldset disabled={busy} className="grid gap-3 sm:grid-cols-2">{roles.filter((role) => !role.is_system).map((role) => <label key={role.id} className="flex gap-2 text-sm"><input type="checkbox" checked={ids.includes(role.id)} onChange={(event) => { setSelected(event.target.checked ? [...ids, role.id] : ids.filter((id) => id !== role.id)); setSaved(false); }} />{role.name}</label>)}{roles.filter((role) => role.is_system && ids.includes(role.id)).map((role) => <label key={role.id} className="flex gap-2 text-sm"><input type="checkbox" checked onChange={() => setSelected(ids.filter((id) => id !== role.id))} />Existing extra default role: {role.name} (clear to revoke)</label>)}</fieldset><Button disabled={busy} onClick={save}>{busy ? "Saving…" : "Save Assignments"}</Button></div>}</ResourceState>;
}

export default function RoleSettings() {
  const resource = useResource("/roles"); const [editing, setEditing] = useState(null); const [userId, setUserId] = useState("");
  return <div className="space-y-6"><section className="rounded-xl border border-border bg-surface p-5"><div className="mb-4 flex items-center justify-between"><h2 className="font-semibold">Roles & Permissions</h2><Button onClick={() => setEditing({})}>New Role</Button></div><ResourceState resource={resource}>{resource.data && <div className="space-y-3">{resource.data.roles.map((role) => <details key={role.id} className="rounded-lg border border-border p-4"><summary className="cursor-pointer text-sm font-medium">{role.name} · {role.permissions.length} permissions{role.is_system ? " · Default" : ""}</summary><p className="my-3 text-sm text-ink-muted">{role.description}</p><p className="break-words text-xs leading-6">{role.permissions.join(", ") || "No additional permissions"}</p>{!role.is_system && <Button className="mt-3" variant="secondary" onClick={() => setEditing(role)}>Edit {role.name}</Button>}</details>)}</div>}</ResourceState></section>
    <section className="rounded-xl border border-border bg-surface p-5"><h2 className="mb-4 font-semibold">User role assignments</h2><SearchSelect label="User" endpoint="/directory/users" value={userId} onChange={setUserId} />{userId && resource.data && <Assignments key={userId} userId={userId} roles={resource.data.roles} />}</section>
    {editing && resource.data && <RoleEditor role={editing.id ? editing : null} permissions={resource.data.permissions} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}
  </div>;
}
