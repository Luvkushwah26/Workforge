import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../services/api";
import { entityUrl } from "../utils/entities";
import { errorMessage } from "../utils/errors";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";

export default function Activity() {
  const [data, setData] = useState(null);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => { api.get("/activity", { params: { offset } }).then(({ data }) => setData(data)).catch((e) => setError(errorMessage(e))); }, [offset]);
  return <div><PageHeader title="Activity" subtitle="A history of changes across your workspace." />{error && <p role="alert">{error}</p>}
    {!data ? <p>Loading activity…</p> : <><ul className="divide-y divide-border rounded-xl border border-border bg-surface">{data.items.map((item) => <li key={item.id} className="p-4"><Link className="text-accent" to={entityUrl(item.entity_type, item.entity_id)}>{item.details.title || `${item.entity_type} #${item.entity_id}`}</Link><p className="text-sm text-ink-muted">{item.action} · {new Date(item.created_at).toLocaleString()}</p></li>)}</ul>{!data.items.length && <p className="py-10">No activity yet.</p>}<div className="mt-4 flex gap-3"><Button variant="secondary" disabled={!offset} onClick={() => setOffset(offset - 25)}>Previous</Button><Button variant="secondary" disabled={offset + 25 >= data.total} onClick={() => setOffset(offset + 25)}>Next</Button></div></>}
  </div>;
}
