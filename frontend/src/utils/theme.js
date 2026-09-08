export function applyTheme(preference, userId) {
  const value = { theme: preference.theme || "system", accent: preference.accent || "orange" };
  const dark = value.theme === "dark" || (value.theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.accent = value.accent;
  if (userId) {
    localStorage.setItem(`workforge_theme_${userId}`, JSON.stringify(value));
    localStorage.setItem("workforge_theme_user", String(userId));
  }
}
