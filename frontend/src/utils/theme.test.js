import { afterEach, expect, test, vi } from "vitest";
import { applyTheme } from "./theme";

afterEach(() => { localStorage.clear(); vi.restoreAllMocks(); });
test("system mode follows OS preference and caches choices per user", () => {
  window.matchMedia = vi.fn(() => ({ matches: true }));
  applyTheme({ theme: "system", accent: "blue" }, 7);
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(document.documentElement.dataset.accent).toBe("blue");
  applyTheme({ theme: "light", accent: "rose" }, 8);
  expect(document.documentElement.dataset.theme).toBe("light");
  expect(JSON.parse(localStorage.getItem("workforge_theme_7")).accent).toBe("blue");
  expect(JSON.parse(localStorage.getItem("workforge_theme_8")).accent).toBe("rose");
});
