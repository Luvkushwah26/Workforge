import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import api from "../services/api";

export default function NotificationBell() {
  const { user, permissions } = useAuth();
  const [count, setCount] = useState(null);
  const scope = (permissions || []).join(",");
  useEffect(() => {
    let active = true; let version = 0;
    const refresh = async () => {
      const request = ++version;
      try { const { data } = await api.get("/notifications", { params: { limit: 1 } }); if (active && request === version) setCount(data.unread_count); }
      catch { if (active && request === version) setCount(null); }
    };
    const visible = () => { if (document.visibilityState === "visible") refresh(); };
    setCount(null); refresh();
    window.addEventListener("focus", refresh);
    window.addEventListener("workforge-notifications-changed", refresh);
    const interval = setInterval(visible, 60000);
    return () => { active = false; clearInterval(interval); window.removeEventListener("focus", refresh); window.removeEventListener("workforge-notifications-changed", refresh); };
  }, [user?.id, scope]);
  return <Link to="/notifications" aria-label={count === null ? "Notifications" : `Notifications (${count} unread)`} className="relative shrink-0 rounded-lg border border-border p-2 text-ink-muted hover:text-accent"><Bell size={20} />{count > 0 && <span className="absolute -right-2 -top-2 rounded-full bg-accent px-1.5 text-xs font-semibold text-white">{count > 99 ? "99+" : count}</span>}</Link>;
}
