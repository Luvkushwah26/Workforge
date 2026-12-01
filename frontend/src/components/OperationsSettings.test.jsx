import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { expect, test, vi } from "vitest";
import api from "../services/api";
import { CompanySettings } from "./OperationsSettings";
import RoleSettings from "./RoleSettings";

vi.mock("../services/api", () => ({ default: { get: vi.fn(), put: vi.fn(), post: vi.fn() } }));

test("company settings retain failed edits and send typed non-secret fields", async () => {
  api.get.mockResolvedValue({ data: { name: "WorkForge", legal_name: "", address: "", phone: "", email: null, website: null, tax_id: "", default_currency: "INR" } });
  api.put.mockRejectedValueOnce(new Error("Save failed")).mockResolvedValue({ data: {} });
  const user = userEvent.setup(); render(<MemoryRouter><CompanySettings /></MemoryRouter>);
  await user.click(await screen.findByRole("button", { name: "Edit Company" }));
  await user.clear(screen.getByLabelText("Company name")); await user.type(screen.getByLabelText("Company name"), "Updated issuer");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.getByLabelText("Company name")).toHaveValue("Updated issuer");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  await waitFor(() => expect(api.put).toHaveBeenLastCalledWith("/settings/company", { name: "Updated issuer", legal_name: "", address: "", phone: "", email: null, website: null, tax_id: "", default_currency: "INR" }));
});

test("custom role editor saves permissions and triggers live permission refresh", async () => {
  api.get.mockImplementation((endpoint) => Promise.resolve({ data: endpoint === "/roles" ? { roles: [{ id: 1, name: "member", is_system: true, description: "Compatibility", permissions: ["tasks.view"] }], permissions: ["tasks.view", "reports.view"] } : { items: [], total: 0 } }));
  api.post.mockResolvedValue({ data: { id: 4 } });
  const changed = vi.fn(); window.addEventListener("workforge-permissions-changed", changed);
  const user = userEvent.setup(); render(<MemoryRouter><RoleSettings /></MemoryRouter>);
  await screen.findByText(/member · 1 permissions/);
  expect(screen.queryByRole("button", { name: "Edit member" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "New Role" }));
  await user.type(screen.getByLabelText("Role name"), "report_reader"); await user.click(screen.getByLabelText("reports.view"));
  await user.click(screen.getByRole("button", { name: "Save Role" }));
  await waitFor(() => expect(api.post).toHaveBeenCalledWith("/roles", { name: "report_reader", description: "", permissions: ["reports.view"] }));
  expect(changed).toHaveBeenCalled(); window.removeEventListener("workforge-permissions-changed", changed);
});
