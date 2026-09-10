import { useState } from "react";
import { Plus, Copy, Trash2 } from "lucide-react";
import Button from "./Button";
import { Field, Input, Select, Textarea } from "./Fields";
import { bulkCreateTasks } from "../services/tasks";
import { errorMessage } from "../utils/errors";
import { SearchSelect } from "./ResourceUI";
import { useResource } from "../hooks/useResource";

const blank = () => ({ key: crypto.randomUUID(), title: "", description: "", project_id: "", category_id: "", assigned_to: "", priority: "medium", status: "todo", deadline: "" });

export default function MultiTaskComposer({ projects = [], categories = [], users = [], onCreated, onCancel, templates = [], allowClient = false, allowAssign = true, searchable = false, defaultClient = "", initialRows, onSubmitRows, header, templateMode = false }) {
  const makeRow = (task = {}) => ({ ...blank(), client_id: defaultClient, ...task, key: crypto.randomUUID(), assigned_to: allowAssign ? task.assigned_to || "" : "", deadline: task.deadline ? task.deadline.slice(0, 10) : "" });
  const [rows, setRows] = useState(() => initialRows?.length ? initialRows.map(makeRow) : [makeRow()]);
  const [errors, setErrors] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [templateSearch, setTemplateSearch] = useState("");
  const templateResource = useResource(searchable && !templateMode ? "/task-templates" : null, { search: templateSearch, limit: 25 });
  const templateOptions = templateResource.data?.items || templates;
  function update(key, field, value) {
    setRows((current) => current.map((row) => row.key === key ? { ...row, [field]: value } : row));
    setErrors([]);
  }
  async function submit(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setErrors([]);
    try {
      const payload = rows.map(({ key: _key, ...row }) => ({ ...row, project_id: row.project_id ? Number(row.project_id) : null, category_id: row.category_id ? Number(row.category_id) : null,
        assigned_to: row.assigned_to ? Number(row.assigned_to) : null, client_id: row.client_id ? Number(row.client_id) : null, deadline: row.deadline ? new Date(`${row.deadline}T23:59:00`).toISOString() : null }));
      if (onSubmitRows) await onSubmitRows(payload);
      else await bulkCreateTasks(payload);
      onCreated();
    } catch (err) {
      setError(errorMessage(err));
      const detail = err.response?.data?.detail;
      if (Array.isArray(detail)) setErrors(detail);
    } finally { setSaving(false); }
  }
  return <form onSubmit={submit} className="space-y-4">
    {header}
    {searchable && !templateMode && <Input aria-label="Search task templates" placeholder="Search task templates…" value={templateSearch} onChange={(e) => setTemplateSearch(e.target.value)} />}
    {templateOptions.length > 0 && <Field label="Start from a template"><Select defaultValue="" disabled={saving} onChange={(e) => {
      const template = templateOptions.find((t) => t.id === Number(e.target.value));
      if (template) setRows(template.tasks.map(makeRow));
    }}><option value="">Choose a template</option>{templateOptions.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</Select></Field>}
    {error && <p role="alert" className="text-sm text-priority-high">{error}</p>}
    {rows.map((row, index) => <fieldset key={row.key} disabled={saving} className="space-y-3 rounded-xl border border-border p-4">
      <legend className="px-2 font-semibold">Task {index + 1}</legend>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" disabled={rows.length >= 100} aria-label={`Duplicate task ${index + 1}`} onClick={() => setRows([...rows, { ...row, key: crypto.randomUUID() }])}><Copy size={14} /> Duplicate</Button>
        <Button type="button" variant="ghost" disabled={rows.length === 1} aria-label={`Remove task ${index + 1}`} onClick={() => setRows(rows.filter((r) => r.key !== row.key))}><Trash2 size={14} /> Remove</Button>
      </div>
      {errors.filter((e) => e.loc?.[2] === index).map((e, i) => <p key={i} className="text-sm text-priority-high">{e.loc[3]}: {e.msg}</p>)}
      <Field label="Title"><Input required maxLength={200} value={row.title} onChange={(e) => update(row.key, "title", e.target.value)} /></Field>
      <Field label="Description"><Textarea value={row.description} onChange={(e) => update(row.key, "description", e.target.value)} /></Field>
      <div className="grid gap-3 sm:grid-cols-2">
        {allowClient && <SearchSelect label="Client" endpoint="/clients" value={row.client_id} onChange={(value) => update(row.key, "client_id", value)} />}
        {[['project_id', 'Project', projects, !templateMode, '/projects/'], ['category_id', 'Category', categories, false, '/categories/'], ...(allowAssign ? [['assigned_to', 'Assignee', users, false, '/directory/users']] : [])].map(([key, label, options, required, endpoint]) => searchable ? <SearchSelect key={key} label={label} endpoint={endpoint} required={required} disabled={saving} value={row[key]} onChange={(value) => update(row.key, key, value)} /> : <Field key={key} label={label}><Select required={required} value={row[key]} onChange={(e) => update(row.key, key, e.target.value)}><option value="">{required ? "Select a project" : "None"}</option>{options.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}</Select></Field>)}
        <Field label="Priority"><Select value={row.priority} onChange={(e) => update(row.key, "priority", e.target.value)}>{["low", "medium", "high"].map((v) => <option key={v} value={v}>{v}</option>)}</Select></Field>
        <Field label="Status"><Select value={row.status} onChange={(e) => update(row.key, "status", e.target.value)}>{["todo", "in_progress", "done"].map((v) => <option key={v} value={v}>{v.replace("_", " ")}</option>)}</Select></Field>
        <Field label="Deadline"><Input type="date" value={row.deadline} onChange={(e) => update(row.key, "deadline", e.target.value)} /></Field>
      </div>
    </fieldset>)}
    <Button type="button" variant="secondary" disabled={saving || rows.length >= 100} onClick={() => setRows([...rows, makeRow()])}><Plus size={15} /> Add another task</Button>
    <div className="sticky bottom-0 flex justify-end gap-2 border-t border-border bg-surface pt-4">
      <Button type="button" variant="secondary" disabled={saving} onClick={onCancel}>Cancel</Button>
      <Button type="submit" disabled={saving}>{saving ? "Saving…" : templateMode ? "Save template" : `Create ${rows.length} ${rows.length === 1 ? "Task" : "Tasks"}`}</Button>
    </div>
  </form>;
}
