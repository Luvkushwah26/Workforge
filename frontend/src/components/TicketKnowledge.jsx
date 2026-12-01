import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useResource } from "../hooks/useResource";
import Button from "./Button";
import { ConfirmAction, Pagination, RecordForm, ResourceState } from "./ResourceUI";

export default function TicketKnowledge({ ticketId }) {
  const { can } = useAuth(); const [offset, setOffset] = useState(0); const [adding, setAdding] = useState(false); const [removing, setRemoving] = useState(null);
  const endpoint = `/support/tickets/${ticketId}/knowledge`;
  const resource = useResource(can("knowledge.view") ? endpoint : null, { offset, limit: 25 });
  const saved = () => { setAdding(false); setRemoving(null); resource.reload(); };
  return <section><div className="mb-4 flex flex-wrap justify-between gap-3"><h2 className="font-semibold">Linked knowledge articles</h2>{can("support.reply") && can("knowledge.view") && <Button onClick={() => setAdding(true)}>Link Article</Button>}</div><p className="mb-4 text-sm text-ink-muted">Internal reference links are available to permitted staff. ClassGuru integration responses do not include these articles.</p>
    <ResourceState resource={resource} empty="No visible articles linked to this ticket."><ul className="space-y-3">{resource.data?.items.map((row) => <li className="flex items-start justify-between gap-3 rounded-xl border border-border bg-surface p-4" key={row.id}><Link className="break-words font-medium text-accent" to={`/knowledge/${row.id}`}>{row.title}</Link>{can("support.reply") && <Button variant="ghost" onClick={() => setRemoving(row)}>Remove Link</Button>}</li>)}</ul></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
    {adding && <RecordForm title="Link Knowledge Article" fields={[{ key: "article_id", label: "Published article", type: "reference", endpoint: "/knowledge/articles?status=published", required: true }]} endpoint={endpoint} onClose={() => setAdding(false)} onSaved={saved} />}
    {removing && <ConfirmAction title="Remove article link" message="Remove this ticket's link? The knowledge article and ticket activity will be retained." method="delete" endpoint={`${endpoint}/${removing.id}`} onClose={() => setRemoving(null)} onSaved={saved} />}
  </section>;
}
