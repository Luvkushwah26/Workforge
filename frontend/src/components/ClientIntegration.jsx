import { useState } from "react";
import { useResource } from "../hooks/useResource";
import { localDate } from "../utils/resourceFormat";
import Button from "./Button";
import Modal from "./Modal";
import { Field, Textarea } from "./Fields";
import { ConfirmAction, DataTable, Pagination, RecordForm, ResourceState } from "./ResourceUI";

export default function ClientIntegration({ client }) {
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const [action, setAction] = useState(null);
  const [issued, setIssued] = useState(null);
  const resource = useResource(`/clients/${client.id}/integration-credentials`, { offset, limit: 25 });
  function saved(row) { setCreating(false); setAction(null); resource.reload(); if (row.api_key) setIssued(row.api_key); }
  return <section><div className="mb-4 flex flex-wrap justify-between gap-3"><div><h2 className="font-semibold">ClassGuru support integration</h2><p className="mt-1 text-sm text-ink-muted">Installation client code: {client.code}</p></div><Button disabled={client.status !== "active"} onClick={() => setCreating(true)}>Create Credential</Button></div><p className="mb-5 text-sm text-ink-muted">Keys are shown once. Configure them on the ClassGuru server. Each installation should have its own credential for independent rotation and revocation.</p>
    <ResourceState resource={resource} empty="No integration credentials created."><DataTable rows={resource.data?.items || []} columns={[{ key: "name", label: "Installation" }, { key: "is_active", label: "Status", render: (r) => r.is_active ? "Active" : "Revoked" }, { key: "expires_at", label: "Expires", render: (r) => localDate(r.expires_at) }, { key: "last_used_at", label: "Last used", render: (r) => localDate(r.last_used_at) }, { key: "actions", label: "Actions", render: (r) => r.is_active && <div className="flex gap-2"><Button variant="secondary" disabled={client.status !== "active"} onClick={() => setAction({ row: r, type: "rotate" })}>Rotate</Button><Button variant="ghost" onClick={() => setAction({ row: r, type: "revoke" })}>Revoke</Button></div> }]} /></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {creating && <RecordForm title="Create Integration Credential" fields={[{ key: "name", label: "Installation name", required: true, maxLength: 120 }, { key: "expires_at", label: "Expires at (optional)", type: "datetime-local" }]} endpoint={`/clients/${client.id}/integration-credentials`} onClose={() => setCreating(false)} onSaved={saved} />}
    {action && <ConfirmAction title={action.type === "rotate" ? "Rotate credential" : "Revoke credential"} message={action.type === "rotate" ? "Replace this key immediately? Update the ClassGuru installation with the new key after rotation." : "Disable this installation key immediately? Existing tickets remain available to staff."} endpoint={`/clients/${client.id}/integration-credentials/${action.row.id}/${action.type}`} onClose={() => setAction(null)} onSaved={saved} />}
    {issued && <Modal title="Save your integration key" onClose={() => setIssued(null)}><p className="mb-4 text-sm text-ink-muted">Copy this key now into the installation’s secure server configuration. It cannot be retrieved again. Do not place it in client-side JavaScript or shared messages.</p><Field label="One-time API key"><Textarea readOnly value={issued} onFocus={(e) => e.target.select()} /></Field><Button className="mt-4" onClick={() => setIssued(null)}>I have saved the key</Button></Modal>}
  </section>;
}
