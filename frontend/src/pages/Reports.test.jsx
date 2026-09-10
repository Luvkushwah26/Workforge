import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { expect, test, vi } from "vitest";
import api from "../services/api";
import Reports from "./Reports";
import Dashboard from "./Dashboard";

vi.mock("../services/api", () => ({ default: { get: vi.fn() } }));
vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ user: { id: 1, name: "Test" }, can: (permission) => permission === "tasks.view" }) }));

test("reports apply dates, retain decimal strings and request the same scoped CSV", async () => {
  const data = { module: "finance", start: "2026-09-01", end: "2026-09-12", timezone: "Asia/Kolkata", metrics: {}, tables: { invoices: { rows: [{ currency: "INR", outstanding_now: "66.77" }], truncated: false } } };
  api.get.mockImplementation((endpoint, options) => Promise.resolve({ data: endpoint === "/reports" ? { modules: ["finance", "tasks"] } : endpoint === "/operations/context" ? { business_date: "2026-09-12" } : options?.responseType === "blob" ? new Blob(["safe,csv"]) : data }));
  const user = userEvent.setup();
  render(<MemoryRouter><Reports /></MemoryRouter>);
  expect(await screen.findByText("66.77")).toBeInTheDocument();
  expect(screen.queryByRole("option", { name: "Attendance" })).not.toBeInTheDocument();
  await user.clear(screen.getByLabelText("Report start date"));
  await user.type(screen.getByLabelText("Report start date"), "2026-09-05");
  await user.click(screen.getByRole("button", { name: "Apply dates" }));
  await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/reports/finance", { params: { start: "2026-09-05", end: "2026-09-12" } }));
  const create = vi.fn(() => "blob:csv"); const revoke = vi.fn();
  vi.stubGlobal("URL", { createObjectURL: create, revokeObjectURL: revoke });
  const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  await user.click(screen.getByRole("button", { name: "Export CSV" }));
  await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/reports/finance", { params: { start: "2026-09-05", end: "2026-09-12", format: "csv" }, responseType: "blob" }));
  expect(click).toHaveBeenCalled();
  await waitFor(() => expect(revoke).toHaveBeenCalled(), { timeout: 2000 });
  click.mockRestore(); vi.unstubAllGlobals();
});

test("business dashboard handles failure and retries without exposing unavailable widgets", async () => {
  api.get.mockRejectedValueOnce(new Error("Network unavailable")).mockResolvedValue({ data: { widgets: [{ key: "my_tasks", title: "My tasks", href: "/tasks?assigned_to=1", metrics: { open: 2 } }], my_open_tasks: [], recent_activity: [] } });
  const user = userEvent.setup();
  render(<MemoryRouter><Dashboard /></MemoryRouter>);
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Retry dashboard" }));
  expect(await screen.findByRole("link", { name: /My tasks/ })).toHaveAttribute("href", "/tasks?assigned_to=1");
  expect(screen.queryByText(/Finance/)).not.toBeInTheDocument();
  expect(screen.getByText("No open tasks assigned to you.")).toBeInTheDocument();
});
