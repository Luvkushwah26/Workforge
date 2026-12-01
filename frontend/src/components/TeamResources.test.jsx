import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import AttendanceClock from "./AttendanceClock";
import ReviewDialog from "./ReviewDialog";
import TicketKnowledge from "./TicketKnowledge";
import { RecordForm } from "./ResourceUI";
import api from "../services/api";

vi.mock("../services/api", () => ({ default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() } }));
vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ can: () => true }) }));
beforeEach(() => vi.clearAllMocks());

test("attendance clock follows server state and shows concurrent check-in errors", async () => {
  const closed = { business_date: "2026-09-09", timezone: "Asia/Kolkata", can_check_in: true, open_session: null, today: null };
  api.get.mockResolvedValue({ data: closed });
  const user = userEvent.setup();
  render(<AttendanceClock employeeId={7} />);
  expect(await screen.findByRole("button", { name: "Check In", exact: true })).toBeEnabled();
  expect(screen.getByRole("button", { name: "Check Out", exact: true })).toBeDisabled();
  api.post.mockRejectedValue({ response: { data: { detail: "Attendance already exists today" } } });
  api.get.mockResolvedValue({ data: { ...closed, can_check_in: false, open_session: { check_in: "2026-09-09T03:30:00Z", working_seconds: 3600 } } });
  await user.click(screen.getByRole("button", { name: "Check In", exact: true }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Attendance already exists today");
  await waitFor(() => expect(screen.getByRole("button", { name: "Check Out", exact: true })).toBeEnabled());
  expect(screen.getByRole("button", { name: "Check In", exact: true })).toBeDisabled();
  expect(api.post).toHaveBeenCalledWith("/attendance/check-in", { employee_id: 7 });
});

test("failed review retains the reviewer note and decision", async () => {
  api.post.mockRejectedValue({ response: { data: { detail: "Another manager must review" } } });
  const saved = vi.fn(); const user = userEvent.setup();
  render(<ReviewDialog endpoint="/attendance/corrections/4/review" subject="Correction #4" status="approved" onClose={vi.fn()} onSaved={saved} />);
  await user.type(screen.getByLabelText("Review note"), "Verified original hours");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Another manager must review");
  expect(screen.getByLabelText("Review note")).toHaveValue("Verified original hours");
  expect(api.post).toHaveBeenCalledWith("/attendance/corrections/4/review", { status: "approved", note: "Verified original hours" });
  expect(saved).not.toHaveBeenCalled();
});

test("ticket knowledge selects published articles and confirms link removal", async () => {
  const article = { id: 8, title: "Safe internal troubleshooting" };
  api.get.mockResolvedValue({ data: { items: [article], total: 1 } });
  api.delete.mockResolvedValue({ data: { ok: true } });
  api.post.mockResolvedValue({ data: article });
  const user = userEvent.setup();
  render(<MemoryRouter><TicketKnowledge ticketId={5} /></MemoryRouter>);
  expect(await screen.findByRole("link", { name: article.title })).toHaveAttribute("href", "/knowledge/8");
  await user.click(screen.getByRole("button", { name: "Link Article", exact: true }));
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/knowledge/articles?status=published", { params: { search: "", offset: 0, limit: 25 } }));
  await user.selectOptions(screen.getByLabelText("Published article", { exact: true }), "8");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  await waitFor(() => expect(api.post).toHaveBeenCalledWith("/support/tickets/5/knowledge", { article_id: 8 }));
  await user.click(screen.getByRole("button", { name: "Remove Link" }));
  expect(api.delete).not.toHaveBeenCalled();
  await user.click(screen.getByRole("button", { name: "Confirm" }));
  await waitFor(() => expect(api.delete).toHaveBeenCalledWith("/support/tickets/5/knowledge/8"));
});

test("declining archive confirmation preserves the form without submitting", async () => {
  const confirmation = vi.spyOn(window, "confirm").mockReturnValue(false);
  const user = userEvent.setup();
  render(<RecordForm title="Archive article" endpoint="/knowledge/articles/8" fields={[{ key: "status", label: "Status", options: ["published", "archived"], default: "published" }]} confirmSave={() => "Archive and retain history?"} onClose={vi.fn()} onSaved={vi.fn()} />);
  await user.selectOptions(screen.getByLabelText("Status"), "archived");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  expect(confirmation).toHaveBeenCalled();
  expect(api.post).not.toHaveBeenCalled();
  expect(screen.getByLabelText("Status")).toHaveValue("archived");
  confirmation.mockRestore();
});
