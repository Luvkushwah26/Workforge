import { useState } from "react";
import { useResource } from "../hooks/useResource";
import { useAuth } from "../hooks/useAuth";
import { localDate } from "../utils/resourceFormat";
import { errorMessage } from "../utils/errors";
import api from "../services/api";
import Button from "./Button";
import { Field, Select, Textarea } from "./Fields";
import { Pagination, ResourceState } from "./ResourceUI";

export default function TicketConversation({ ticket }) {
  const { can } = useAuth();
  const [offset, setOffset] = useState(0);
  const [content, setContent] = useState("");
  const [kind, setKind] = useState("reply");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const resource = useResource(`/support/tickets/${ticket.id}/messages`, { offset, limit: 25 });
  async function send(event) { event.preventDefault(); setBusy(true); setError(""); try { await api.post(`/support/tickets/${ticket.id}/messages`, { content, is_internal: kind === "note" }); setContent(""); setOffset(0); resource.reload(); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); } }
  return <section><h2 className="mb-4 font-semibold">Conversation</h2>
    {can("support.reply") && <form className="mb-6 space-y-3 rounded-xl border border-border bg-surface p-4" onSubmit={send}>
      <Field label="Message type"><Select value={kind} disabled={busy} onChange={(e) => setKind(e.target.value)}><option value="reply">Reply — visible to client</option><option value="note">Internal staff note — staff only</option></Select></Field>
      <Field label={kind === "note" ? "Internal note" : "Reply"}><Textarea required maxLength={20000} value={content} disabled={busy} onChange={(e) => setContent(e.target.value)} /></Field>
      <p className="text-xs text-ink-muted">{kind === "note" ? "Internal notes are excluded from all ClassGuru API responses." : "The client integration can read this reply."}</p>{error && <p role="alert" className="text-priority-high">{error}</p>}<Button disabled={busy}>{busy ? "Sending…" : kind === "note" ? "Add Staff Note" : "Send Reply"}</Button>
    </form>}
    <ResourceState resource={resource} empty="No replies or notes yet."><ul className="space-y-3">{resource.data?.items.map((r) => <li key={r.id} className={`rounded-xl border border-border p-5 ${r.is_internal ? "bg-accent-muted" : "bg-surface"}`}><div className="mb-2 flex flex-wrap justify-between gap-2 text-xs text-ink-muted"><span>{r.is_internal ? "Internal staff note" : r.source === "classguru" ? "Client reply" : "Staff reply"} · {r.author_id ? `User #${r.author_id}` : "ClassGuru"}</span><time>{localDate(r.created_at)}</time></div><p className="whitespace-pre-wrap break-words text-sm">{r.content}</p></li>)}</ul></ResourceState><Pagination total={resource.data?.total} offset={offset} setOffset={setOffset} />
  </section>;
}
