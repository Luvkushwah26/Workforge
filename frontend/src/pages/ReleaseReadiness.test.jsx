import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { test, expect, vi } from "vitest";
import api from "../services/api";
import Projects from "./Projects";
import Profile from "./Profile";
import NotificationBell from "../components/NotificationBell";
import TaskTemplates from "../components/TaskTemplates";

vi.mock("../services/api", () => ({ default: { get: vi.fn(), put: vi.fn(), post: vi.fn(), delete: vi.fn() } }));
vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ user: { id: 7, role: "admin", name: "Reviewer", email: "review@example.com" }, permissions: ["tasks.view"], can: () => true }) }));

test("project deep links filter the real screen and failed edits retain input", async () => {
  api.get.mockResolvedValue({ data: [{ id: 4, name: "Alpha", description: "Existing" }], headers: { "x-total-count": "1" } });
  api.put.mockRejectedValue(new Error("Conflict"));
  render(<MemoryRouter initialEntries={["/projects?project_id=4"]}><Projects /></MemoryRouter>);
  await screen.findByText("Alpha");
  expect(api.get).toHaveBeenCalledWith("/projects/", { params: { search: "", project_id: "4", offset: 0, limit: 25 } });
  const user = userEvent.setup(); await user.click(screen.getByRole("button", { name: "Edit" }));
  await user.clear(screen.getByLabelText("Name")); await user.type(screen.getByLabelText("Name"), "Keep project edit");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  await screen.findByRole("alert"); expect(screen.getByLabelText("Name")).toHaveValue("Keep project edit");
});

test("profile requests bounded tasks and real actor-filtered activity", async () => {
  api.get.mockResolvedValue({ data: { items: [], total: 0 } });
  render(<MemoryRouter><Profile /></MemoryRouter>);
  await screen.findByText("No recorded activity yet.");
  expect(api.get).toHaveBeenCalledWith("/tasks/", { params: { assigned_to: 7, offset: 0, limit: 25 } });
  expect(api.get).toHaveBeenCalledWith("/activity", { params: { actor_id: 7, offset: 0, limit: 25 } });
});

test("header unread badge refreshes after reads and clears stale count on failure", async () => {
  api.get.mockResolvedValueOnce({ data: { unread_count: 3 } }).mockResolvedValueOnce({ data: { unread_count: 0 } }).mockRejectedValueOnce(new Error("Offline"));
  render(<MemoryRouter><NotificationBell /></MemoryRouter>);
  await screen.findByRole("link", { name: "Notifications (3 unread)" });
  window.dispatchEvent(new Event("workforge-notifications-changed"));
  await screen.findByRole("link", { name: "Notifications (0 unread)" });
  window.dispatchEvent(new Event("focus"));
  await waitFor(() => expect(screen.getByRole("link", { name: "Notifications", exact: true })).toBeInTheDocument());
});

test("template editor sends independent reusable rows without requiring a fixed project", async () => {
  api.get.mockResolvedValue({ data: { items: [], total: 0 } }); api.post.mockResolvedValue({ data: { id: 9 } });
  render(<MemoryRouter><TaskTemplates /></MemoryRouter>);
  const user = userEvent.setup(); await user.click(screen.getByRole("button", { name: "New template" }));
  await user.type(screen.getByLabelText("Template name"), "Reusable setup");
  await user.type(screen.getByLabelText("Title"), "First step");
  await user.click(screen.getByRole("button", { name: "Duplicate task 1" }));
  await user.clear(screen.getAllByLabelText("Title")[1]); await user.type(screen.getAllByLabelText("Title")[1], "Second step");
  await user.click(screen.getByRole("button", { name: "Save template" }));
  await waitFor(() => expect(api.post).toHaveBeenCalledWith("/task-templates", { name: "Reusable setup", tasks: [expect.objectContaining({ title: "First step", project_id: null }), expect.objectContaining({ title: "Second step", project_id: null })] }));
});

test("project removal uses the real confirmation component and retains errors", async () => {
  api.get.mockResolvedValue({ data: [{ id: 4, name: "Retained project" }], headers: {} });
  api.delete.mockRejectedValueOnce(new Error("Could not remove"));
  render(<MemoryRouter><Projects /></MemoryRouter>);
  const user = userEvent.setup(); await user.click(await screen.findByRole("button", { name: "Delete", exact: true }));
  expect(screen.getByRole("dialog", { name: "Delete project" })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Confirm", exact: true }));
  await screen.findByRole("alert"); expect(screen.getByText("Retained project")).toBeInTheDocument();
});
