import axios from "axios";

// Vite exposes env vars prefixed with VITE_ on import.meta.env.
// Set VITE_API_URL in a .env file when deploying somewhere other than localhost.
const baseURL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("workforge_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("workforge_token");
      // Full reload clears all in-memory state cleanly; simplest correct
      // behavior for a session expiring while the user is mid-task.
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export default api;
