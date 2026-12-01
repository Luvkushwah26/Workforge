import { useEffect, useState } from "react";
import api from "../services/api";
import { useResource } from "../hooks/useResource";
import { errorMessage } from "../utils/errors";
import PageHeader from "../components/PageHeader";
import Button from "../components/Button";
import { Field, Input, Select } from "../components/Fields";
import MetricGrid from "../components/MetricGrid";
import { humanize as metricLabel } from "../utils/resourceFormat";

export default function Reports() {
  const context = useResource("/operations/context");
  const catalog = useResource("/reports");
  const [module, setModule] = useState("");
  const [range, setRange] = useState({ start: "", end: "" });
  const [applied, setApplied] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");
  const available = catalog.data?.modules || [];
  const selected = module || available[0] || "";
  useEffect(() => {
    if (context.data) {
      const dates = { start: `${context.data.business_date.slice(0, 7)}-01`, end: context.data.business_date };
      setRange(dates); setApplied(dates);
    }
  }, [context.data]);
  const result = useResource(selected && applied ? `/reports/${selected}` : null, applied || {});
  async function download() {
    setExporting(true); setError("");
    try {
      const response = await api.get(`/reports/${selected}`, { params: { ...applied, format: "csv" }, responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a"); link.href = url; link.download = `workforge-${selected}-${applied.start}-${applied.end}.csv`;
      document.body.appendChild(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (failure) { setError(errorMessage(failure)); }
    finally { setExporting(false); }
  }
  return <div><PageHeader title="Reports" subtitle="Current business health and activity in a selected period." />
    <form className="mb-6 flex flex-wrap items-end gap-3 rounded-xl border border-border bg-surface p-4" onSubmit={(event) => { event.preventDefault(); setApplied({ ...range }); setError(""); }}>
      <Field label="Report module"><Select value={selected} onChange={(event) => setModule(event.target.value)}>{available.map((key) => <option key={key} value={key}>{metricLabel(key)}</option>)}</Select></Field>
      <Field label="Report start date"><Input type="date" required value={range.start} onChange={(event) => setRange({ ...range, start: event.target.value })} /></Field>
      <Field label="Report end date"><Input type="date" required min={range.start} value={range.end} onChange={(event) => setRange({ ...range, end: event.target.value })} /></Field>
      <Button type="submit" disabled={!selected || result.loading}>Apply dates</Button>
      <Button type="button" variant="secondary" disabled={!result.data || result.loading || exporting} onClick={download}>{exporting ? "Exporting…" : "Export CSV"}</Button>
    </form>
    {(error || result.error || catalog.error || context.error) && <p role="alert" className="mb-4 text-danger">{error || result.error || catalog.error || context.error}</p>}
    {(result.loading || catalog.loading || context.loading) && <p role="status">Loading report…</p>}
    {!catalog.loading && !catalog.error && !available.length && <p>No reports are available with your current permissions.</p>}
    {result.data && !result.loading && !result.error && <section className="space-y-5">
      <div className="text-sm text-ink-muted"><p>{metricLabel(selected)} · {result.data.start} – {result.data.end} · {result.data.timezone}{result.data.scope && ` · ${metricLabel(result.data.scope)}`}</p>{result.data.note && <p className="mt-2">{result.data.note}</p>}</div>
      {Object.keys(result.data.metrics).length > 0 && <div className="rounded-xl border border-border bg-surface p-5"><MetricGrid metrics={result.data.metrics} /></div>}
      {Object.entries(result.data.tables).map(([name, group]) => <section key={name} className="overflow-hidden rounded-xl border border-border bg-surface"><h2 className="border-b border-border px-5 py-4 font-display font-semibold">{metricLabel(name)}</h2>
        {!group.rows.length ? <p className="p-5 text-sm text-ink-muted">No matching records.</p> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-surface-hover text-ink-muted"><tr>{Object.keys(group.rows[0]).map((key) => <th key={key} className="px-5 py-3 font-medium">{metricLabel(key)}</th>)}</tr></thead><tbody className="divide-y divide-border">{group.rows.map((row, index) => <tr key={index}>{Object.entries(row).map(([key, value]) => <td key={key} className="max-w-72 break-words px-5 py-3">{value ?? "Unassigned"}</td>)}</tr>)}</tbody></table></div>}
        {group.truncated && <p className="p-4 text-sm text-ink-muted">Showing the first {group.limit} groups. Narrow the report dates where applicable. CSV uses the same limit.</p>}
      </section>)}
    </section>}
  </div>;
}
