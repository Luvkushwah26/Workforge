import { NavLink } from "react-router-dom";
import { LayoutDashboard, FolderKanban, ListChecks, Tags, Users, LogOut, Flame } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import Avatar from "./Avatar";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/projects", label: "Projects", icon: FolderKanban },
  { to: "/tasks", label: "Tasks", icon: ListChecks },
  { to: "/calendar", label: "Calendar", icon: ListChecks, group: "WORK" },
  { to: "/categories", label: "Categories", icon: Tags },
  { to: "/team", label: "Team", icon: Users, adminOnly: true },
  { to: "/employees", label: "Employees", icon: Users, group: "TEAM", permission: "employees.view" },
  { to: "/attendance", label: "Attendance", icon: ListChecks, group: "TEAM", permission: "attendance.view" },
  { to: "/leave", label: "Leave", icon: ListChecks, group: "TEAM", permission: "leave.view" },
  { to: "/crm", label: "CRM", icon: FolderKanban, group: "CUSTOMERS", permission: "crm.view" },
  { to: "/clients", label: "Clients", icon: Users, group: "CUSTOMERS", permission: "clients.view" },
  { to: "/support", label: "Support", icon: ListChecks, group: "CUSTOMERS", permission: "support.view" },
  { to: "/subscriptions", label: "Subscriptions", icon: ListChecks, group: "CUSTOMERS", permission: "subscriptions.view" },
  { to: "/invoices", label: "Invoices", icon: ListChecks, group: "FINANCE", permission: "billing.view" },
  { to: "/payments", label: "Payments", icon: ListChecks, group: "FINANCE", permission: "billing.view" },
  { to: "/expenses", label: "Expenses", icon: ListChecks, group: "FINANCE", permission: "expenses.view" },
  { to: "/documents", label: "Documents", icon: FolderKanban, group: "RESOURCES", permission: "documents.view" },
  { to: "/knowledge", label: "Knowledge Base", icon: FolderKanban, group: "RESOURCES", permission: "knowledge.view" },
  { to: "/assets", label: "Assets", icon: FolderKanban, group: "RESOURCES", permission: "assets.view" },
  { to: "/activity", label: "Activity", icon: ListChecks, group: "INSIGHTS" },
  { to: "/reports", label: "Reports", icon: ListChecks, group: "INSIGHTS", permission: "reports.view" },
  { to: "/notifications", label: "Notifications", icon: ListChecks, group: "SYSTEM" },
  { to: "/settings", label: "Settings", icon: Tags, group: "SYSTEM" },
];

export default function Sidebar({ onNavigate }) {
  const { user, logout, can } = useAuth();

  return (
    <aside className="flex h-screen w-60 shrink-0 flex-col border-r border-border bg-surface">
      <div className="flex items-center gap-2 px-5 py-5">
        <div className="flex h-7 w-7 items-center justify-center rounded-md bg-accent text-bg">
          <Flame size={16} strokeWidth={2.5} />
        </div>
        <span className="font-display text-[15px] font-semibold tracking-tight text-ink">
          WorkForge
        </span>
      </div>

      <nav className="flex-1 space-y-3 overflow-y-auto px-3" onClick={(event) => { if (event.target.closest("a")) onNavigate?.(); }}>
        {["OVERVIEW", "WORK", "CUSTOMERS", "FINANCE", "TEAM", "RESOURCES", "INSIGHTS", "SYSTEM"].filter((group) => NAV_ITEMS.some((item) => (!item.adminOnly || user?.role === "admin") && (!item.permission || can(item.permission)) && (item.group || (item.to === "/" ? "OVERVIEW" : item.to === "/team" ? "TEAM" : "WORK")) === group)).map((group) => <details key={group} open className="space-y-1">
          <summary className="cursor-pointer px-3 py-2 text-xs font-semibold tracking-wider text-ink-faint">{group}</summary>
        {NAV_ITEMS.filter((item) => (!item.adminOnly || user?.role === "admin") && (!item.permission || can(item.permission)) && (item.group || (item.to === "/" ? "OVERVIEW" : item.to === "/team" ? "TEAM" : "WORK")) === group).map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                isActive
                  ? "bg-accent-muted text-accent"
                  : "text-ink-muted hover:bg-surface-hover hover:text-ink"
              }`
            }
          >
            <item.icon size={17} />
            {item.label}
          </NavLink>
        ))}</details>)}
      </nav>

      <div className="border-t border-border p-3">
        <NavLink
          to="/profile"
          className="flex items-center gap-2.5 rounded-lg px-2 py-2 text-sm transition hover:bg-surface-hover"
        >
          <Avatar name={user?.name} size={30} />
          <div className="min-w-0 flex-1">
            <p className="truncate font-medium text-ink">{user?.name}</p>
            <p className="truncate text-xs capitalize text-ink-muted">{user?.role}</p>
          </div>
        </NavLink>
        <button
          onClick={logout}
          className="mt-1 flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-ink-muted transition hover:bg-surface-hover hover:text-ink"
        >
          <LogOut size={17} />
          Log out
        </button>
      </div>
    </aside>
  );
}
