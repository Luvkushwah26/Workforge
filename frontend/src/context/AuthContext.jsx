import { useEffect, useState } from "react";
import * as authService from "../services/auth";
import api from "../services/api";
import { applyTheme } from "../utils/theme";

import { AuthContext } from "./auth";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [permissions, setPermissions] = useState([]);
  const [preferences, setPreferences] = useState({ theme: "system", accent: "orange", notifications_enabled: true });

  const userId = user?.id;

  useEffect(() => {
    if (!userId) return;
    let active = true; let version = 0;
    const refresh = async () => {
      const request = ++version;
      try { const response = await api.get("/auth/permissions"); if (active && request === version) setPermissions(response.data); }
      catch { if (active && request === version) setPermissions([]); }
    };
    const visible = () => { if (document.visibilityState === "visible") refresh(); };
    window.addEventListener("focus", refresh);
    window.addEventListener("workforge-permissions-changed", refresh);
    document.addEventListener("visibilitychange", visible);
    refresh();
    const interval = setInterval(visible, 60000);
    return () => { active = false; clearInterval(interval); window.removeEventListener("focus", refresh); window.removeEventListener("workforge-permissions-changed", refresh); document.removeEventListener("visibilitychange", visible); };
  }, [userId]);

  useEffect(() => {
    if (!userId) { setPermissions([]); return; }
    let active = true;
    api.get("/preferences").then((prefs) => {
      if (!active) return;
      setPreferences(prefs.data);
      applyTheme(prefs.data, userId);
    }).catch(() => { /* Keep the immediate local theme if preference refresh fails. */ });
    return () => { active = false; };
  }, [userId]);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => applyTheme(preferences, userId);
    media.addEventListener("change", sync);
    return () => media.removeEventListener("change", sync);
  }, [preferences, userId]);

  async function savePreferences(next) {
    const previous = preferences;
    setPreferences(next);
    applyTheme(next, user.id);
    try { await api.put("/preferences", next); }
    catch (error) { setPreferences(previous); applyTheme(previous, user.id); throw error; }
  }

  useEffect(() => {
    const token = localStorage.getItem("workforge_token");
    if (!token) {
      setLoading(false);
      return;
    }

    authService
      .getCurrentUser()
      .then(setUser)
      .catch(() => localStorage.removeItem("workforge_token"))
      .finally(() => setLoading(false));
  }, []);

  async function login(username, password) {
    const { access_token } = await authService.login(username, password);
    localStorage.setItem("workforge_token", access_token);
    const me = await authService.getCurrentUser();
    setUser(me);
    return me;
  }

  function logout() {
    localStorage.removeItem("workforge_token");
    localStorage.removeItem("workforge_theme_user");
    applyTheme({ theme: "system", accent: "orange" });
    setUser(null);
  }

  const value = { user, setUser, loading, login, logout, isAuthenticated: !!user, permissions, can: (code) => permissions.includes(code), preferences, savePreferences };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
