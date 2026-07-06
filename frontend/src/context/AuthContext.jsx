import { createContext, useEffect, useState } from "react";
import * as authService from "../services/auth";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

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
    setUser(null);
  }

  const value = { user, setUser, loading, login, logout, isAuthenticated: !!user };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
