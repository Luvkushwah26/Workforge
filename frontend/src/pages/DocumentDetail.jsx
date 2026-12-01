import { Link, useParams } from "react-router-dom";
import { useResource } from "../hooks/useResource";
import { entityUrl } from "../utils/entities";
import { localDate } from "../utils/resourceFormat";
import { formatFileSize } from "../utils/format";
import PageHeader from "../components/PageHeader";
import { ResourceState } from "../components/ResourceUI";
import DocumentsPanel from "../components/DocumentsPanel";

export default function DocumentDetail() {
  const { id } = useParams();
  const resource = useResource(`/documents/${id}`);
  const row = resource.data;
  return <div><Link className="mb-4 block text-accent" to="/documents">Documents / Detail</Link><ResourceState resource={resource}>{row && <><PageHeader title={row.title} subtitle={`${row.original_filename} · ${formatFileSize(row.size)} · ${localDate(row.created_at)}`} />{row.entity_id && <Link className="mb-4 block text-accent" to={entityUrl(row.entity_type, row.entity_id)}>Open linked record</Link>}<p className="mb-3 whitespace-pre-wrap text-sm">{row.notes}</p><dl className="mb-6 grid gap-3 rounded-xl border border-border bg-surface p-4 sm:grid-cols-2">{Object.entries(row.details).map(([key, value]) => <div key={key}><dt className="text-xs text-ink-muted">{key}</dt><dd className="break-words">{value}</dd></div>)}</dl><DocumentsPanel entityType={row.entity_type} entityId={row.entity_id} /></>}</ResourceState></div>;
}
