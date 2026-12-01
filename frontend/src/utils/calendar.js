export const calendarModules = { task: "Tasks", crm: "CRM follow-ups", support: "Support SLA", subscription: "Subscriptions", invoice: "Invoices", leave: "Approved leave", asset: "Asset renewals" };
export function dateOffset(value, offset) { const date = new Date(`${value}T12:00:00Z`); date.setUTCDate(date.getUTCDate() + offset); return date.toISOString().slice(0, 10); }
export function calendarRange(value, view) {
  const date = new Date(`${value}T12:00:00Z`);
  if (view === "day") return { start: value, end: value };
  if (view === "week") { const start = dateOffset(value, -(date.getUTCDay() + 6) % 7); return { start, end: dateOffset(start, 6) }; }
  const first = `${value.slice(0, 7)}-01`; const start = dateOffset(first, -(new Date(`${first}T12:00:00Z`).getUTCDay() + 6) % 7);
  date.setUTCMonth(date.getUTCMonth() + 1, 0); const last = date.toISOString().slice(0, 10); const end = dateOffset(last, 6 - (date.getUTCDay() + 6) % 7);
  return { start, end };
}
export function datesBetween(start, end) { const dates = []; for (let day = start; day <= end; day = dateOffset(day, 1)) dates.push(day); return dates; }
export function eventOnDay(event, day, timezone) {
  const format = (value) => new Date(value).toLocaleDateString("en-CA", { timeZone: timezone });
  const first = format(event.starts_at);
  const last = format(event.all_day ? new Date(new Date(event.ends_at).getTime() - 1) : event.ends_at);
  return first <= day && last >= day;
}
