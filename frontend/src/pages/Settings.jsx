import { useState } from "react";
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
  const { preferences, savePreferences, can } = useAuth();
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  async function change(key, value) {
    setError(""); setSaving(true);
    try { await savePreferences({ ...preferences, [key]: value }); }
    catch (err) { setError(errorMessage(err)); }
    finally { setSaving(false); }
  }
  return <div><PageHeader title="Settings" subtitle="Make WorkForge feel like your workspace." />
    <section className="max-w-xl space-y-5 rounded-xl border border-border bg-surface p-6">
      <h2 className="font-display font-semibold">Appearance</h2>
      {error && <p role="alert" className="text-priority-high">{error}</p>}
      <Field label="Theme"><Select disabled={saving} value={preferences.theme} onChange={(e) => change("theme", e.target.value)}>{["light", "dark", "system"].map((mode) => <option key={mode} value={mode}>{mode[0].toUpperCase() + mode.slice(1)}</option>)}</Select></Field>
      <Field label="Accent"><Select disabled={saving} value={preferences.accent} onChange={(e) => change("accent", e.target.value)}>{["blue", "purple", "green", "orange", "rose"].map((color) => <option key={color} value={color}>{color[0].toUpperCase() + color.slice(1)}</option>)}</Select></Field>
      <label className="flex gap-3 text-sm"><input type="checkbox" disabled={saving} checked={preferences.notifications_enabled} onChange={(e) => change("notifications_enabled", e.target.checked)} /> Enable in-app notifications</label>
      <p className="text-sm text-ink-muted">Preferences are saved to your account.</p>
    </section>{can("settings.manage") && <><ProductCatalog /><CatalogSettings title="Support Category" endpoint="/support/categories" fields={[{ key: "name", label: "Name", required: true, maxLength: 100 }, { key: "sla_hours", label: "Normal-priority SLA (hours)", type: "number", min: 1, default: 24, required: true }, { key: "is_active", label: "Active", type: "checkbox", default: true }]} /></>}{can("documents.manage") && <CatalogSettings title="Document Category" endpoint="/document-categories" fields={[{ key: "name", label: "Name", required: true, maxLength: 100 }]} />}{can("subscriptions.manage") && <CatalogSettings title="Subscription Plan" endpoint="/plans" fields={planFields} />}{can("expenses.manage") && <CatalogSettings title="Expense Category" endpoint="/expense-categories" fields={[{ key: "name", label: "Name", required: true, maxLength: 120 }, { key: "is_active", label: "Active", type: "checkbox", default: true }]} />}{can("attendance.view") && <AttendanceSettings />}{can("leave.manage") && <CatalogSettings title="Leave Type" endpoint="/leave-types" fields={[...categoryFields, { key: "is_paid", label: "Paid leave", type: "checkbox", default: true }]} />}{can("knowledge.manage") && <CatalogSettings title="Knowledge Category" endpoint="/knowledge/categories" fields={categoryFields} />}{can("assets.manage") && <CatalogSettings title="Asset Category" endpoint="/asset-categories" fields={categoryFields} />}</div>;
}
