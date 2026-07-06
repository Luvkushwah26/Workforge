export const PRIORITY_META = {
  low: { label: "Low", color: "var(--color-priority-low)" },
  medium: { label: "Medium", color: "var(--color-priority-medium)" },
  high: { label: "High", color: "var(--color-priority-high)" },
};

export const STATUS_META = {
  todo: { label: "Todo", color: "var(--color-status-todo)" },
  in_progress: { label: "In Progress", color: "var(--color-status-progress)" },
  done: { label: "Done", color: "var(--color-status-done)" },
};

export function formatDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export function formatDateTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatFileSize(bytes) {
  if (bytes == null) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function initials(name = "") {
  return name
    .split(" ")
    .map((part) => part[0])
    .filter(Boolean)
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function isOverdue(task) {
  if (!task.deadline || task.status === "done") return false;
  return new Date(task.deadline) < new Date();
}
