import { humanize } from "../utils/resourceFormat";

export default function MetricGrid({ metrics }) {
  return <dl className="grid grid-cols-2 gap-4 sm:grid-cols-3">{Object.entries(metrics).map(([key, value]) => <div key={key} className="min-w-0"><dt className="text-xs text-ink-muted">{humanize(key)}</dt><dd className="mt-1 break-words font-display text-xl font-semibold text-ink">{value ?? "—"}</dd></div>)}</dl>;
}
