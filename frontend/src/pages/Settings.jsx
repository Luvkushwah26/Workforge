import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Button from "../components/Button";
import RoleSettings from "../components/RoleSettings";
import TaskTemplates from "../components/TaskTemplates";
import { CompanySettings, ReminderSettings, JobHistory, SystemSettings } from "../components/OperationsSettings";
import { useResource } from "../hooks/useResource";
import { useAuth } from "../hooks/useAuth";
import PageHeader from "../components/PageHeader";
import { Field, Select } from "../components/Fields";
import { errorMessage } from "../utils/errors";
import ProductCatalog from "../components/ProductCatalog";
import CatalogSettings from "../components/CatalogSettings";
import AttendanceSettings from "../components/AttendanceSettings";
import { planFields } from "../utils/financeFields";

const categoryFields = [{ key: "name", label: "Name", required: true, maxLength: 120 }, { key: "is_active", label: "Active", type: "checkbox", default: true }];

export default function Settings() {
  const { preferences, savePreferences, can, user } = useAuth();
  const context = useResource("/operations/context");
  const [params, setParams] = useSearchParams();
  const sections = [
    ["appearance", "Appearance", true], ["notifications", "Notifications", true], ["general", "General", can("settings.manage")],
    ["company", "Company / Billing", can("settings.manage")], ["users", "Users", user?.role === "admin"], ["roles", "Roles & Permissions", can("settings.manage")],
    ["tasks", "Task Settings", can("tasks.view")], ["clients", "Clients / CRM", can("settings.manage")], ["support", "Support", can("settings.manage")],
    ["subscriptions", "Subscriptions", can("subscriptions.manage")], ["expenses", "Expenses", can("expenses.manage")],
    ["attendance", "Attendance / Leave", can("attendance.view") || can("leave.manage")],
    ["resources", "Resources", can("documents.manage") || can("knowledge.manage") || can("assets.manage")],
    ["integrations", "Integrations", can("settings.manage")], ["security", "Security / Jobs", can("settings.manage")],
  ].filter((entry) => entry[2]);
  const selected = sections.some(([key]) => key === params.get("section")) ? params.get("section") : "appearance";
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  async function change(key, value) {
    setError(""); setSaving(true);
    try { await savePreferences({ ...preferences, [key]: value }); }
    catch (err) { setError(errorMessage(err)); }
    finally { setSaving(false); }
  }
  return <div><PageHeader title="Settings" subtitle="Make WorkForge feel like your workspace." />
    <nav aria-label="Settings sections" className="mb-6 flex flex-wrap gap-2">{sections.map(([key, label]) => <Button key={key} variant={selected === key ? "primary" : "ghost"} onClick={() => setParams({ section: key })}>{label}</Button>)}</nav>
    {["appearance", "notifications"].includes(selected) && <section className="max-w-xl space-y-5 rounded-xl border border-border bg-surface p-6">
      <h2 className="font-display font-semibold">{selected === "appearance" ? "Appearance" : "Notification Preferences"}</h2>
      {error && <p role="alert" className="text-priority-high">{error}</p>}
      {selected === "appearance" && <><Field label="Theme"><Select disabled={saving} value={preferences.theme} onChange={(e) => change("theme", e.target.value)}>{["light", "dark", "system"].map((mode) => <option key={mode} value={mode}>{mode[0].toUpperCase() + mode.slice(1)}</option>)}</Select></Field>
      <Field label="Accent"><Select disabled={saving} value={preferences.accent} onChange={(e) => change("accent", e.target.value)}>{["blue", "purple", "green", "orange", "rose"].map((color) => <option key={color} value={color}>{color[0].toUpperCase() + color.slice(1)}</option>)}</Select></Field></>}
      <label className="flex gap-3 text-sm"><input type="checkbox" disabled={saving} checked={preferences.notifications_enabled} onChange={(e) => change("notifications_enabled", e.target.checked)} /> Enable in-app notifications</label>
      <p className="text-sm text-ink-muted">Preferences are saved to your account.</p>
    </section>}
    {selected === "notifications" && can("settings.manage") && <div className="mt-6"><ReminderSettings /></div>}
    {selected === "general" && <SystemSettings />}
    {selected === "company" && <CompanySettings onSaved={context.reload} />}
    {selected === "roles" && <RoleSettings />}
    {selected === "users" && <section className="rounded-xl border border-border bg-surface p-5"><h2 className="mb-3 font-semibold">Authentication accounts</h2><p className="mb-4 text-sm text-ink-muted">Manage login accounts separately from optional employee profiles. Deactivation preserves linked history.</p><Link className="text-accent" to="/team">Manage users</Link></section>}
    {selected === "tasks" && <section className="space-y-3 rounded-xl border border-border bg-surface p-5"><h2 className="font-semibold">Task configuration</h2><p className="text-sm text-ink-muted">Manage task categories, reusable tags, templates, saved filters and recurrence from the task workspace.</p><div className="flex flex-wrap gap-4"><Link className="text-accent" to="/categories">Task categories</Link><Link className="text-accent" to="/tasks">Open task workspace</Link></div></section>}
    {selected === "tasks" && <TaskTemplates />}
    {selected === "clients" && <><ProductCatalog /><p className="mt-5 text-sm text-ink-muted">Products are shared by client installations and subscription plans. Client statuses and CRM pipeline stages retain the validated lifecycle rules.</p></>}
    {selected === "support" && <CatalogSettings title="Support Category" endpoint="/support/categories" fields={[{ key: "name", label: "Name", required: true, maxLength: 100 }, { key: "sla_hours", label: "Normal-priority SLA (hours)", type: "number", min: 1, default: 24, required: true }, { key: "is_active", label: "Active", type: "checkbox", default: true }]} />}
    {selected === "subscriptions" && <CatalogSettings title="Subscription Plan" endpoint="/plans" fields={planFields} defaults={{ currency: context.data?.default_currency }} />}
    {selected === "expenses" && <CatalogSettings title="Expense Category" endpoint="/expense-categories" fields={categoryFields} />}
    {selected === "attendance" && <>{can("attendance.view") && <AttendanceSettings />}{can("leave.manage") && <CatalogSettings title="Leave Type" endpoint="/leave-types" fields={[...categoryFields, { key: "is_paid", label: "Paid leave", type: "checkbox", default: true }]} />}</>}
    {selected === "resources" && <>{can("documents.manage") && <CatalogSettings title="Document Category" endpoint="/document-categories" fields={[{ key: "name", label: "Name", required: true, maxLength: 100 }]} />}{can("knowledge.manage") && <CatalogSettings title="Knowledge Category" endpoint="/knowledge/categories" fields={categoryFields} />}{can("assets.manage") && <CatalogSettings title="Asset Category" endpoint="/asset-categories" fields={categoryFields} />}</>}
    {selected === "integrations" && <section className="space-y-4 rounded-xl border border-border bg-surface p-5"><h2 className="font-semibold">ClassGuru support integration</h2><p className="text-sm text-ink-muted">Open a client's Integrations section to issue, rotate or revoke its support credential. New secrets are shown once and existing secrets cannot be retrieved. Archived clients and disabled credentials cannot submit tickets. Retry IDs prevent duplicate submissions.</p><Link className="inline-block text-accent" to="/clients">Choose a client integration</Link></section>}
    {selected === "security" && <><SystemSettings /><JobHistory /></>}
  </div>;
}
