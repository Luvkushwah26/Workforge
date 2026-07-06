import api from "./api";

export async function login(username, password) {
  // FastAPI's OAuth2PasswordRequestForm expects x-www-form-urlencoded, not JSON.
  const body = new URLSearchParams({ username, password });
  const { data } = await api.post("/auth/login", body, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return data;
}

export async function getCurrentUser() {
  const { data } = await api.get("/auth/me");
  return data;
}

export async function logout() {
  await api.post("/auth/logout");
}
