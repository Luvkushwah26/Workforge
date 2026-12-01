export const humanize = (value) => String(value || "").replaceAll("_", " ").replace(/\b\w/g, (v) => v.toUpperCase());
export const localDate = (value) => value ? new Date(value).toLocaleString() : "—";

