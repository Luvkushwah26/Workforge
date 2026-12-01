import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { listUsers, createUser, deleteUser, updateUser } from "../services/users";
import { RecordForm } from "../components/ResourceUI";
import { useAuth } from "../hooks/useAuth";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import Modal from "../components/Modal";
import Avatar from "../components/Avatar";
import { Field, Input, Select } from "../components/Fields";
import { formatDate } from "../utils/format";
import { errorMessage } from "../utils/errors";

const EMPTY_FORM = { name: "", username: "", email: "", role: "member", password: "" };

export default function Team() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState(null);

  function refresh() {
    return listUsers({ search, offset, limit: 25 }).then(setUsers);
  }

  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    listUsers({ search, offset, limit: 25 }).then((rows) => { if (active) setUsers(rows); })
      .catch((err) => { if (active) setError(errorMessage(err)); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [search, offset]);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await createUser(form);
      setShowCreate(false);
      setForm(EMPTY_FORM);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    if (!confirm("Remove this team member? This cannot be undone.")) return;
    setError("");
    try { await deleteUser(id); await refresh(); }
    catch (err) { setError(errorMessage(err)); }
  }

  async function toggleActive(member) {
    const active = member.is_active !== 0;
    if (!window.confirm(`${active ? "Deactivate" : "Reactivate"} ${member.name}? Their linked history will be retained.`)) return;
    setError("");
    try { await updateUser(member.id, { is_active: active ? 0 : 1 }); await refresh(); }
    catch (err) { setError(errorMessage(err)); }
  }

  return (
    <div>
      <PageHeader
        title="Team"
        subtitle="Everyone with access to WorkForge."
        action={
          <Button onClick={() => setShowCreate(true)}>
            <Plus size={16} /> Add Member
          </Button>
        }
      />

      <div className="mb-5"><Input aria-label="Search users" placeholder="Search users…" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} /></div>
      {editing && <RecordForm title="Edit account" fields={[{ key: "name", label: "Name", required: true, maxLength: 120 }, { key: "email", label: "Email", type: "email", required: true }, { key: "role", label: "Compatibility role", options: ["admin", "manager", "member"] }]} initial={editing} endpoint={`/users/${editing.id}`} method="put" onClose={() => setEditing(null)} onSaved={() => { setEditing(null); refresh(); }} />}
      {error && !showCreate && <p role="alert" className="mb-4 text-sm text-priority-high">{error}</p>}
      {loading ? (
        <p className="text-ink-muted">Loading team…</p>
      ) : (
        <div className="overflow-hidden rounded-xl border border-border bg-surface">
          <ul className="divide-y divide-border">
            {!users.length && <li className="px-5 py-6 text-sm text-ink-muted">No accounts match your search.</li>}
            {users.map((member) => (
              <li key={member.id} className="flex flex-wrap items-center gap-3 px-5 py-3.5">
                <Avatar name={member.name} size={34} />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-ink">{member.name}</p>
                  <p className="truncate text-xs text-ink-muted">
                    @{member.username} · {member.email}
                  </p>
                </div>
                <span className="rounded-full bg-surface-hover px-2.5 py-1 text-xs font-medium capitalize text-ink-muted">
                  {member.role}{member.is_active === 0 ? " · Inactive" : ""}
                </span>
                <span className="hidden text-xs text-ink-faint sm:block">
                  Joined {formatDate(member.created_at)}
                </span>
                <Button variant="ghost" onClick={() => setEditing(member)}>Edit</Button>
                {member.id !== currentUser.id && <Button variant="secondary" onClick={() => toggleActive(member)}>{member.is_active === 0 ? "Reactivate" : "Deactivate"}</Button>}
                {member.id !== currentUser.id && (
                  <button
                    onClick={() => handleDelete(member.id)}
                    className="rounded-md p-1 text-ink-faint transition hover:bg-surface-hover hover:text-priority-high"
                    aria-label={`Remove ${member.name}`}
                  >
                    <Trash2 size={15} />
                  </button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-4 flex gap-3"><Button variant="secondary" disabled={!offset || loading} onClick={() => setOffset(Math.max(0, offset - 25))}>Previous users</Button><Button variant="secondary" disabled={users.length < 25 || loading} onClick={() => setOffset(offset + 25)}>More users</Button></div>
      {showCreate && (
        <Modal title="Add Team Member" onClose={() => setShowCreate(false)}>
          <form onSubmit={handleCreate} className="space-y-4">
            {error && <p className="text-sm text-priority-high">{error}</p>}
            <Field label="Full name">
              <Input
                autoFocus
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </Field>
            <Field label="Username">
              <Input
                required
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
              />
            </Field>
            <Field label="Email">
              <Input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </Field>
            <Field label="Role">
              <Select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                <option value="member">Member</option>
                <option value="manager">Manager</option>
                <option value="admin">Admin</option>
              </Select>
            </Field>
            <Field label="Temporary password">
              <Input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="At least 8 characters"
              />
            </Field>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? "Adding…" : "Add Member"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
