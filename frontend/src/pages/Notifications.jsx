import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../services/api";
import { entityUrl } from "../utils/entities";
import { errorMessage } from "../utils/errors";
import Button from "../components/Button";
import PageHeader from "../components/PageHeader";
import { useAuth } from "../hooks/useAuth";

export default function Notifications() {
  const { permissions } = useAuth();
  const scope = (permissions || []).join(",");
  const [data, setData] = useState(null);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState("");
  const refresh = useCallback(() => api.get("/notifications", { params: { offset, limit: 25 } }).then(({ data: result }) => setData(result)), [offset]);
  useEffect(() => { let active = true; setData(null); setError(""); api.get("/notifications", { params: { offset, limit: 25 } }).then(({ data }) => { if (active) setData(data); }).catch((err) => { if (active) setError(errorMessage(err)); }); return () => { active = false; }; }, [offset, scope]);
  async function read(path) { try { await api.post(path); await refresh(); window.dispatchEvent(new Event("workforge-notifications-changed")); } catch (err) { setError(errorMessage(err)); } }
  return <div><PageHeader title={`Notifications${data ? ` (${data.unread_count} unread)` : ""}`} action={<Button variant="secondary" onClick={() => read("/notifications/read-all")}>Mark all read</Button>} />
    {error && <p role="alert" className="text-priority-high">{error}</p>}
    {!data ? <p>Loading notifications…</p> : <><ul className="divide-y divide-border rounded-xl border border-border bg-surface">{data.items.map((item) => <li key={item.id} className="flex items-start justify-between gap-3 p-4">
      <Link to={entityUrl(item.entity_type, item.entity_id)} onClick={() => read(`/notifications/${item.id}/read`)}><p className={item.is_read ? "text-ink-muted" : "font-semibold text-ink"}>{item.title}</p><p className="text-sm text-ink-muted">{item.message}</p></Link>
      {!item.is_read && <Button variant="ghost" onClick={() => read(`/notifications/${item.id}/read`)}>Mark read</Button>}</li>)}</ul>
      {!data.items.length && <p className="py-10 text-center text-ink-muted">You’re all caught up.</p>}
      <div className="mt-4 flex gap-3"><Button variant="secondary" disabled={offset === 0} onClick={() => setOffset(offset - 25)}>Previous</Button><Button variant="secondary" disabled={offset + 25 >= data.total} onClick={() => setOffset(offset + 25)}>Next</Button></div></>}
  </div>;
}
