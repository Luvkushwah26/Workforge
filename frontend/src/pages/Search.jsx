import { Link, useSearchParams } from "react-router-dom";
import { useResource } from "../hooks/useResource";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { ResourceState } from "../components/ResourceUI";

export default function Search() {
  const [params, setParams] = useSearchParams(); const query = params.get("q") || ""; const type = params.get("resource") || ""; const offset = Math.max(0, Number(params.get("offset")) || 0);
  const resource = useResource(query.trim().length >= 2 ? "/search" : null, { q: query, resource: type || undefined, offset, limit: 5 });
  function page(kind, next) { setParams({ q: query, resource: kind, offset: next }); }
  return <div><PageHeader title="Search" subtitle="Names and titles beginning with your search text. Private notes and article content are excluded." />{query.length < 2 ? <p className="rounded-xl border border-border p-6">Enter at least two characters in the search above.</p> : <><p className="mb-5 text-sm text-ink-muted">Results for “{query}”{type && <Button variant="ghost" onClick={() => setParams({ q: query })}>All resources</Button>}</p><ResourceState resource={resource}>{resource.data && <>{resource.data.groups.every((group) => !group.items.length) && <p className="rounded-xl border border-dashed border-border p-8 text-center text-ink-muted">No accessible records match this prefix.</p>}<div className="grid gap-5 lg:grid-cols-2">{resource.data.groups.filter((group) => group.items.length || type === group.type).map((group) => <section key={group.type} className="rounded-xl border border-border bg-surface p-5"><h2 className="mb-3 font-semibold">{group.label}</h2><ul className="divide-y divide-border">{group.items.map((item) => <li key={item.id}><Link className="block break-words py-3 text-sm text-accent" to={item.href}>{item.title}</Link></li>)}</ul><div className="mt-3 flex gap-3">{offset > 0 && <Button variant="ghost" onClick={() => page(group.type, Math.max(0, offset - 5))}>Previous results</Button>}{group.has_more && <Button variant="ghost" onClick={() => page(group.type, offset + 5)}>More {group.label}</Button>}</div></section>)}</div></>}</ResourceState></>}</div>;
}
