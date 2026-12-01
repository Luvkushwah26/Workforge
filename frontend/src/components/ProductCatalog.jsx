import { useState } from "react";
import { useResource } from "../hooks/useResource";
import Button from "./Button";
import { Input, Select } from "./Fields";
import { DataTable, Pagination, RecordForm, ResourceState } from "./ResourceUI";

const fields = [{ key: "name", label: "Product name", required: true, maxLength: 120 }, { key: "description", label: "Description", type: "textarea", maxLength: 5000 }, { key: "is_active", label: "Available for new use", type: "checkbox", default: true }];

export default function ProductCatalog() {
  const [editing, setEditing] = useState(null);
  const [search, setSearch] = useState("");
  const [active, setActive] = useState("true");
  const [offset, setOffset] = useState(0);
  const resource = useResource("/products", { search, active, offset, limit: 25 });
  return <section className="mt-8 space-y-4"><div className="flex justify-between"><div><h2 className="font-semibold">Products and services</h2><p className="text-sm text-ink-muted">Manage the catalog used by clients and CRM.</p></div><Button onClick={() => setEditing({})}>Add Product</Button></div><div className="flex gap-3"><Input aria-label="Search product catalog" value={search} placeholder="Search products…" onChange={(e) => { setSearch(e.target.value); setOffset(0); }} /><Select aria-label="Product availability" value={active} onChange={(e) => { setActive(e.target.value); setOffset(0); }}><option value="true">Available</option><option value="false">Inactive</option></Select></div><ResourceState resource={resource}><DataTable rows={resource.data?.items || []} columns={[{ key: "name", label: "Product" }, { key: "description", label: "Description" }, { key: "action", label: "Action", render: (r) => <Button variant="ghost" onClick={() => setEditing(r)}>Edit</Button> }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />{editing && <RecordForm title={editing.id ? "Edit Product" : "New Product"} fields={fields} initial={editing} endpoint={`/products${editing.id ? `/${editing.id}` : ""}`} method={editing.id ? "put" : "post"} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); resource.reload(); }} />}</section>;
}
