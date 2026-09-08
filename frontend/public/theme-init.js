/* Apply only cached preferences before React and styles paint. No credentials here. */
try {
  const user = localStorage.getItem("workforge_theme_user");
  const preference = JSON.parse(localStorage.getItem(`workforge_theme_${user}`) || "null") || { theme: "system", accent: "orange" };
  document.documentElement.dataset.theme = preference.theme === "dark" || (preference.theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches) ? "dark" : "light";
  document.documentElement.dataset.accent = ["blue", "purple", "green", "orange", "rose"].includes(preference.accent) ? preference.accent : "orange";
} catch { document.documentElement.dataset.theme = "dark"; }
