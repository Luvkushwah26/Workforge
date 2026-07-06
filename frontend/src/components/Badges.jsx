import { PRIORITY_META, STATUS_META } from "../utils/format";

export function PriorityBadge({ priority }) {
  const meta = PRIORITY_META[priority] ?? PRIORITY_META.medium;
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium"
      style={{ backgroundColor: `${meta.color}1a`, color: meta.color }}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: meta.color }} />
      {meta.label}
    </span>
  );
}

export function StatusBadge({ status }) {
  const meta = STATUS_META[status] ?? STATUS_META.todo;
  const isActive = status === "in_progress";
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium"
      style={{ backgroundColor: `${meta.color}1a`, color: meta.color }}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${isActive ? "animate-pulse-glow" : ""}`}
        style={{ backgroundColor: meta.color }}
      />
      {meta.label}
    </span>
  );
}

// The colored left-edge bar used on task rows/cards to make priority
// scannable at a glance without reading text - this app's one signature detail.
export function PriorityEdge({ priority }) {
  const meta = PRIORITY_META[priority] ?? PRIORITY_META.medium;
  return <span className="block w-1 self-stretch rounded-full" style={{ backgroundColor: meta.color }} />;
}
