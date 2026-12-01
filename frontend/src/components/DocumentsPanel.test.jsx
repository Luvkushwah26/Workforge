import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import userEvent from "@testing-library/user-event";
import { vi, test, expect } from "vitest";
import DocumentsPanel from "./DocumentsPanel";
import api from "../services/api";

vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ can: () => true, user: { id: 1 } }) }));
vi.mock("../services/api", () => ({ default: { get: vi.fn(), post: vi.fn() } }));

test("support uploads default to staff-only and retain file on failure", async () => {
  api.get.mockResolvedValue({ data: { items: [], total: 0 }, headers: {} });
  api.post.mockRejectedValue({ response: { data: { detail: "Upload size exceeded" } } });
  const user = userEvent.setup();
  render(<MemoryRouter><DocumentsPanel entityType="support_ticket" entityId={17} /></MemoryRouter>);
  await user.click(screen.getByRole("button", { name: "Upload Document", exact: true }));
  expect(screen.getByLabelText("Share this attachment with the client integration")).not.toBeChecked();
  const file = new File(["synthetic staff file"], "note.txt", { type: "text/plain" });
  await user.upload(screen.getByLabelText("File", { exact: true }), file);
  expect(screen.getByLabelText("File", { exact: true }).files).toHaveLength(1);
  expect(screen.getByRole("button", { name: "Upload", exact: true })).toBeEnabled();
  // JSDOM's native required-file validity ignores user-event's FileList setter.
  // Submit the populated form here; real browser smoke covers native validation.
  fireEvent.submit(screen.getByRole("dialog").querySelector("form"));
  await waitFor(() => expect(api.post).toHaveBeenCalled());
  const payload = api.post.mock.calls.at(-1)[1];
  expect(payload.get("entity_type")).toBe("support_ticket");
  expect(payload.get("entity_id")).toBe("17");
  expect(payload.get("is_internal")).toBe("true");
  expect(await screen.findByRole("alert")).toHaveTextContent("Upload size exceeded");
  expect(screen.getByLabelText("File", { exact: true }).files[0]).toBe(file);
});
