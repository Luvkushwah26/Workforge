import { useState } from "react";
import { useResource } from "../hooks/useResource";
import Button from "./Button";
import { DataTable, Pagination, RecordForm, ResourceState } from "./ResourceUI";
import { Select } from "./Fields";

export default function CatalogSettings({ title, endpoint, fields, editable = true, defaults = {} }) {
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState(null);
  const [active, setActive] = useState("true");
  const hasActive = fields.some((field) => field.key === "is_active");
  const resource = useResource(endpoint, { offset, limit: 25, ...(hasActive ? { active } : {}) });
  return <section className="mt-8"><div className="mb-4 flex justify-between"><h2 className="font-semibold">{title}</h2><Button onClick={() => setEditing({})}>Add {title}</Button></div>{hasActive && <Select className="mb-4 max-w-xs" aria-label={`${title} status`} value={active} onChange={(e) => { setActive(e.target.value); setOffset(0); }}><option value="true">Active</option><option value="false">Inactive</option></Select>}<ResourceState resource={resource}><DataTable rows={resource.data?.items || []} columns={[{ key: "name", label: "Name" }, ...(fields.some((f) => f.key === "sla_hours") ? [{ key: "sla_hours", label: "SLA hours" }] : []), ...(editable ? [{ key: "actions", label: "Actions", render: (row) => <Button variant="ghost" onClick={() => setEditing(row)}>Edit</Button> }] : [])]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />{editing && <RecordForm title={`${editing.id ? "Edit" : "Add"} ${title}`} fields={fields} initial={{ ...defaults, ...editing }} endpoint={`${endpoint}${editing.id ? `/${editing.id}` : ""}`} method={editing.id ? "put" : "post"} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}</section>;
}
