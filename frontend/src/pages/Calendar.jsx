import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useResource } from "../hooks/useResource";
import { calendarModules, calendarRange, dateOffset, datesBetween, eventOnDay } from "../utils/calendar";
import { entityUrl } from "../utils/entities";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Input, Select } from "../components/Fields";
import { Pagination, ResourceState } from "../components/ResourceUI";

export default function Calendar() {
  const [params] = useSearchParams();
  const requestedDate = params.get("date") || "";
  const parsedDate = new Date(`${requestedDate}T12:00:00Z`);
  const initialDate = /^\d{4}-\d{2}-\d{2}$/.test(requestedDate) && !Number.isNaN(parsedDate.getTime()) && parsedDate.toISOString().startsWith(requestedDate) ? requestedDate : "";
  const context = useResource("/operations/context"); const [chosen, setChosen] = useState(initialDate); const [view, setView] = useState("month"); const [kind, setKind] = useState(params.get("kind") in calendarModules ? params.get("kind") : ""); const [offset, setOffset] = useState(0);
  const anchor = chosen || context.data?.business_date;
  const range = anchor ? calendarRange(anchor, view) : null;
  const resource = useResource(range ? "/calendar" : null, { ...range, ...(kind ? { kind } : {}), offset, limit: 100 });
  const days = range ? datesBetween(range.start, range.end) : [];
  const change = (value) => { setChosen(value); setOffset(0); };
  function move(direction) { if (view !== "month") return change(dateOffset(anchor, direction * (view === "week" ? 7 : 1))); const date = new Date(`${anchor.slice(0, 7)}-01T12:00:00Z`); date.setUTCMonth(date.getUTCMonth() + direction); change(date.toISOString().slice(0, 10)); }
  return <div><PageHeader stackOnMobile title="Calendar" subtitle="Deadlines, renewals and team leave across your permitted modules." />
    <ResourceState resource={context}>{anchor && <><div className="mb-5 flex flex-wrap items-center gap-3"><Button variant="secondary" aria-label="Previous period" onClick={() => move(-1)}>←</Button><Button variant="secondary" onClick={() => change(context.data.business_date)}>Today</Button><Button variant="secondary" aria-label="Next period" onClick={() => move(1)}>→</Button><Input aria-label="Calendar date" type="date" value={anchor} onChange={(e) => { if (e.target.value) change(e.target.value); }} /><Select aria-label="Calendar view" value={view} onChange={(e) => { setView(e.target.value); setOffset(0); }}><option value="month">Month</option><option value="week">Week</option><option value="day">Day</option></Select><Select aria-label="Calendar module" value={kind} onChange={(e) => { setKind(e.target.value); setOffset(0); }}><option value="">All permitted modules</option>{Object.entries(calendarModules).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</Select></div><p className="mb-4 text-sm text-ink-muted">{range.start} – {range.end} · {context.data.timezone}</p>
    <ResourceState resource={{ ...resource, data: resource.data ? { ...resource.data, items: undefined } : null }}>{resource.data && <><div className={view === "day" ? "space-y-4" : "grid grid-cols-1 gap-2 sm:grid-cols-7"}>{days.map((day) => { const events = resource.data.items.filter((event) => eventOnDay(event, day, context.data.timezone)); return <section key={day} className={`min-w-0 rounded-xl border p-3 ${day === context.data.business_date ? "border-accent bg-accent-muted" : "border-border bg-surface"} ${view === "month" && day.slice(0, 7) !== anchor.slice(0, 7) ? "opacity-60" : ""}`}><h2 className="mb-3 text-sm font-semibold">{new Date(`${day}T12:00:00Z`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", timeZone: "UTC" })}</h2>{events.length ? <ul className="space-y-2">{events.map((event) => <li key={event.key}><Link className="block break-words rounded-lg bg-surface-hover p-2 text-xs hover:text-accent" to={entityUrl(event.entity_type, event.entity_id)}><span className="block text-[10px] text-ink-muted">{calendarModules[event.kind]}{!event.all_day && ` · ${new Date(event.starts_at).toLocaleTimeString(undefined, { timeZone: context.data.timezone, hour: "2-digit", minute: "2-digit" })}`}</span>{event.title}</Link></li>)}</ul> : <p className="text-xs text-ink-faint">No events</p>}</section>; })}</div>{resource.data.total > 100 && <p className="mt-4 text-sm text-ink-muted">This period contains more events. Each page displays up to 100; narrow the module or date view to see fewer.</p>}<Pagination total={resource.data.total} offset={offset} setOffset={setOffset} limit={100} /></>}</ResourceState>
    </>}</ResourceState></div>;
}
