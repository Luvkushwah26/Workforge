export const employeeFields = [
  { key: "name", label: "Employee name", required: true, maxLength: 200 },
  { key: "user_id", label: "Linked login (optional)", type: "reference", endpoint: "/directory/users" },
  { key: "department", label: "Department", maxLength: 120 }, { key: "designation", label: "Designation", maxLength: 120 },
  { key: "manager_id", label: "Manager", type: "reference", endpoint: "/employees" },
  { key: "phone", label: "Phone", maxLength: 40 }, { key: "email", label: "Email", type: "email" },
  { key: "joining_date", label: "Joining date", type: "date", required: true }, { key: "end_date", label: "Employment end date", type: "date" },
  { key: "status", label: "Employment status", options: ["active", "probation", "inactive", "terminated"], default: "active", required: true },
  { key: "skills", label: "Skills (comma separated)", type: "tags", default: [] }, { key: "notes", label: "Private HR notes", type: "textarea", maxLength: 10000 },
];
export const articleFields = [
  { key: "title", label: "Article title", required: true, maxLength: 250 },
  { key: "category_id", label: "Knowledge category", type: "reference", endpoint: "/knowledge/categories", required: true },
  { key: "status", label: "Publication status", options: ["draft", "published", "archived"], default: "draft", required: true },
  { key: "tags", label: "Tags (comma separated)", type: "tags", default: [] },
  { key: "content", label: "Article content", type: "textarea", maxLength: 100000, required: true },
];
export const assetFields = [
  { key: "name", label: "Asset name", required: true, maxLength: 200 },
  { key: "category_id", label: "Asset category", type: "reference", endpoint: "/asset-categories", required: true },
  { key: "provider", label: "Vendor / provider", maxLength: 200 }, { key: "reference", label: "Identifier / reference", maxLength: 250 },
  { key: "employee_id", label: "Assigned employee", type: "reference", endpoint: "/employees" }, { key: "client_id", label: "Assigned client", type: "reference", endpoint: "/clients" },
  { key: "start_date", label: "Purchase / start date", type: "date" }, { key: "expiry_date", label: "Renewal / expiry date", type: "date" },
  { key: "cost", label: "Cost", type: "money", min: 0 }, { key: "currency", label: "Currency", default: "INR", required: true, maxLength: 3 },
  { key: "status", label: "Asset status", options: ["active", "in_stock", "maintenance", "retired", "lost"], default: "active", required: true }, { key: "notes", label: "Notes", type: "textarea", maxLength: 10000 },
];
export const employeeReference = { key: "employee_id", label: "Employee", type: "reference", endpoint: "/employees", required: true };
export const leaveFields = [
  { key: "leave_type_id", label: "Leave type", type: "reference", endpoint: "/leave-types", required: true },
  { key: "start_date", label: "Start date", type: "date", required: true }, { key: "end_date", label: "End date (inclusive)", type: "date", required: true },
  { key: "reason", label: "Reason", type: "textarea", required: true, maxLength: 5000 },
];
export const correctionFields = [
  { key: "date", label: "Attendance date", type: "date", required: true },
  { key: "attendance_status", label: "Requested attendance status", options: ["present", "late", "absent"], default: "present", required: true },
  { key: "check_in", label: "Correct check-in (your local time)", type: "datetime-local" }, { key: "check_out", label: "Correct check-out (your local time)", type: "datetime-local" },
  { key: "reason", label: "Reason for correction", type: "textarea", required: true, maxLength: 5000 },
];
export const resourceConfig = {
  employees: { title: "Employees", singular: "Employee", endpoint: "/employees", permission: "employees", fields: employeeFields, entity: "employee", statuses: ["active", "probation", "inactive", "terminated"] },
  knowledge: { title: "Knowledge Base", singular: "Article", endpoint: "/knowledge/articles", permission: "knowledge", fields: articleFields, entity: "knowledge_article", statuses: ["draft", "published", "archived"], catalog: "/knowledge/categories" },
  assets: { title: "Assets", singular: "Asset", endpoint: "/assets", permission: "assets", fields: assetFields, entity: "asset", statuses: ["active", "in_stock", "maintenance", "retired", "lost"], catalog: "/asset-categories" },
};
export const durationLabel = (seconds) => `${Math.floor(seconds / 3600)}h ${Math.floor(seconds % 3600 / 60)}m`;
