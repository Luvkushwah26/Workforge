import { useState } from "react";
import Button from "./Button";
import Modal from "./Modal";
import { Field, Input, Textarea } from "./Fields";
import { SearchSelect } from "./ResourceUI";
import api from "../services/api";
import { errorMessage } from "../utils/errors";

const blankItem = () => ({ description: "", quantity: "1", unit_price: "0.00" });

export default function InvoiceEditor({ initial = {}, clientId, defaultCurrency = "INR", onSaved, onClose }) {
  const [values, setValues] = useState(() => ({ client_id: initial.client_id || clientId || "", subscription_id: initial.subscription_id || "", issue_date: initial.issue_date || new Date().toLocaleDateString("en-CA"), due_date: initial.due_date || "", currency: initial.currency || defaultCurrency, discount: initial.discount || "0.00", tax_rate: initial.tax_rate || "0.00", notes: initial.notes || "" }));
  const [items, setItems] = useState(() => initial.items?.map(({ description, quantity, unit_price }) => ({ description, quantity, unit_price })) || [blankItem()]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const change = (key, value) => setValues((v) => ({ ...v, [key]: value }));
  async function save(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const payload = { ...values, client_id: Number(values.client_id), subscription_id: values.subscription_id ? Number(values.subscription_id) : null, items };
      const result = initial.id ? await api.put(`/invoices/${initial.id}`, payload) : await api.post("/invoices", payload);
      onSaved(result.data);
    } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }
  return <Modal title={initial.id ? "Edit Draft Invoice" : "New Invoice"} width="max-w-4xl" onClose={() => { if (!busy) onClose(); }}><form onSubmit={save} className="space-y-5">{error && <p role="alert" className="text-priority-high">{error}</p>}<fieldset disabled={busy} className="space-y-5"><div className="grid gap-4 sm:grid-cols-2"><SearchSelect label="Client" endpoint="/finance/clients" required value={values.client_id} onChange={(value) => { change("client_id", value); change("subscription_id", ""); }} /><SearchSelect label="Subscription (optional)" endpoint="/subscriptions" value={values.subscription_id} onChange={(value) => change("subscription_id", value)} />{[["issue_date", "Issue date", "date"], ["due_date", "Due date", "date"], ["currency", "Currency (ISO code)", "text"]].map(([key, label, type]) => <Field key={key} label={label}><Input required type={type} value={values[key]} maxLength={key === "currency" ? 3 : undefined} onChange={(e) => change(key, e.target.value)} /></Field>)}</div>
    <section aria-label="Invoice items" className="space-y-3"><h3 className="font-semibold">Line items</h3>{items.map((item, index) => <fieldset key={index} className="rounded-xl border border-border p-4"><legend className="px-1 text-sm">Item {index + 1}</legend><div className="grid gap-3 sm:grid-cols-4">{[["description", "Description", "text"], ["quantity", "Quantity", "number"], ["unit_price", "Unit price", "number"]].map(([key, label, type]) => <div key={key} className={key === "description" ? "sm:col-span-2" : ""}><Field label={`${label} ${index + 1}`}><Input required type={type} value={item[key]} maxLength={500} min={key === "quantity" ? "0.001" : "0"} step={key === "quantity" ? "0.001" : "0.01"} onChange={(e) => setItems((rows) => rows.map((row, i) => i === index ? { ...row, [key]: e.target.value } : row))} /></Field></div>)}</div><Button type="button" variant="ghost" disabled={items.length === 1} onClick={() => setItems((rows) => rows.filter((_, i) => i !== index))}>Remove item {index + 1}</Button></fieldset>)}<Button type="button" variant="secondary" disabled={items.length >= 100} onClick={() => setItems((rows) => [...rows, blankItem()])}>Add line item</Button></section>
    <div className="grid gap-4 sm:grid-cols-2">{[["discount", "Invoice discount amount"], ["tax_rate", "Tax rate (%)"]].map(([key, label]) => <Field key={key} label={label}><Input required type="number" min="0" max={key === "tax_rate" ? 100 : undefined} step="0.01" value={values[key]} onChange={(e) => change(key, e.target.value)} /></Field>)}</div><p className="text-sm text-ink-muted">Amounts use two decimal places. Tax applies after the invoice discount. Save to review the calculated total before issuing.</p><Field label="Notes"><Textarea maxLength={10000} value={values.notes} onChange={(e) => change("notes", e.target.value)} /></Field></fieldset><div className="flex justify-end gap-3"><Button type="button" variant="secondary" disabled={busy} onClick={onClose}>Cancel</Button><Button disabled={busy}>{busy ? "Saving…" : "Save Draft"}</Button></div></form></Modal>;
}
