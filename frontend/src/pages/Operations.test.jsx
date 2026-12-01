import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { expect, test, vi } from "vitest";
import Calendar from "./Calendar";
import Search from "./Search";
import GlobalSearch from "../components/GlobalSearch";
import api from "../services/api";

vi.mock("../services/api", () => ({ default: { get: vi.fn() } }));

test("global search navigates to bounded grouped results and entity links", async () => {
  api.get.mockResolvedValue({ data: { groups: [{ type: "task", label: "Tasks", offset: 0, has_more: true, items: [{ id: 3, title: "Needle task", href: "/tasks/3" }] }], limit: 5 } });
  const user = userEvent.setup();
  render(<MemoryRouter><GlobalSearch /><Routes><Route path="/" element={<p>Search your workspace</p>} /><Route path="/search" element={<Search />} /></Routes></MemoryRouter>);
  await user.type(screen.getByLabelText("Global search"), "Needle");
  await user.click(screen.getByRole("button", { name: "Search WorkForge" }));
  expect(await screen.findByRole("link", { name: "Needle task" })).toHaveAttribute("href", "/tasks/3");
  await user.click(screen.getByRole("button", { name: "More Tasks" }));
  await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/search", { params: { q: "Needle", resource: "task", offset: 5, limit: 5 } }));
});

test("calendar changes module/view with bounded API dates and usable links", async () => {
  api.get.mockImplementation((endpoint) => Promise.resolve({ data: endpoint === "/operations/context" ? { business_date: "2026-09-12", timezone: "Asia/Kolkata" } : { items: [{ key: "tasks:3", kind: "task", entity_type: "task", entity_id: 3, title: "Needle deadline", starts_at: "2026-09-12T03:30:00Z", ends_at: "2026-09-12T03:30:00Z", all_day: false }], total: 1, timezone: "Asia/Kolkata" } }));
  const user = userEvent.setup();
  render(<MemoryRouter><Calendar /></MemoryRouter>);
  expect(await screen.findByRole("link", { name: /Needle deadline/ })).toHaveAttribute("href", "/tasks/3");
  await user.selectOptions(screen.getByLabelText("Calendar view"), "day");
  await user.selectOptions(screen.getByLabelText("Calendar module"), "task");
  await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/calendar", { params: { start: "2026-09-12", end: "2026-09-12", kind: "task", offset: 0, limit: 100 } }));
});
