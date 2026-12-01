import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, test, expect } from "vitest";
import TicketConversation from "./TicketConversation";
import api from "../services/api";

vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ can: () => true }) }));
vi.mock("../services/api", () => ({ default: { get: vi.fn(), post: vi.fn() } }));

test("staff notes explicitly submit private visibility and failed replies retain text", async () => {
  api.get.mockResolvedValue({ data: { items: [], total: 0 }, headers: {} });
  api.post.mockResolvedValue({ data: {} });
  const user = userEvent.setup();
  render(<TicketConversation ticket={{ id: 17 }} />);
  await user.selectOptions(screen.getByLabelText("Message type"), "note");
  await user.type(screen.getByLabelText("Internal note", { exact: true }), "Staff-only investigation");
  await user.click(screen.getByRole("button", { name: "Add Staff Note" }));
  await waitFor(() => expect(api.post).toHaveBeenCalledWith("/support/tickets/17/messages", { content: "Staff-only investigation", is_internal: true }));
  await waitFor(() => expect(screen.getByLabelText("Internal note", { exact: true })).toHaveValue(""));
  api.post.mockRejectedValue({ response: { data: { detail: "Reopen this ticket" } } });
  await user.selectOptions(screen.getByLabelText("Message type"), "reply");
  await user.type(screen.getByLabelText("Reply", { exact: true }), "Retain this public reply");
  await user.click(screen.getByRole("button", { name: "Send Reply" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Reopen this ticket");
  expect(screen.getByLabelText("Reply", { exact: true })).toHaveValue("Retain this public reply");
});
