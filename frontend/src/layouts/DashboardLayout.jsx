import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import GlobalSearch from "../components/GlobalSearch";
import NotificationBell from "../components/NotificationBell";
import { useState } from "react";
import { Menu, X } from "lucide-react";

export default function DashboardLayout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="flex h-screen bg-bg">
      <div className="hidden md:block"><Sidebar /></div>
      {open && <div className="fixed inset-0 z-40 flex md:hidden"><button aria-label="Close navigation" className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} /><div className="relative"><Sidebar onNavigate={() => setOpen(false)} /><button aria-label="Close navigation" className="absolute right-2 top-4 rounded bg-surface p-2" onClick={() => setOpen(false)}><X size={18} /></button></div></div>}
      <main className="min-w-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 pt-4 sm:px-8"><button aria-label="Open navigation" aria-expanded={open} className="rounded-lg border border-border p-2 md:hidden" onClick={() => setOpen(true)}><Menu size={20} /></button><GlobalSearch /><NotificationBell /></div>
        <div className="mx-auto max-w-6xl px-4 py-5 sm:px-8 sm:py-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
