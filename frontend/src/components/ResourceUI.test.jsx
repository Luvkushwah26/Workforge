import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, test, expect } from "vitest";
import { RecordForm, SearchSelect } from "./ResourceUI";
import api from "../services/api";

vi.mock("../services/api", () => ({ default: { get: vi.fn(), post: vi.fn() } }));

test("customer form retains edits on validation failure and keeps decimal amounts as strings", async () => {
  api.post.mockRejectedValue({ response: { data: { detail: [{ loc: ["body", "name"], msg: "Name unavailable" }] } } });
  const user = userEvent.setup();
  render(<RecordForm title="New Client" endpoint="/clients" fields={[{ key: "name", label: "Name", required: true }, { key: "amount", label: "Amount", type: "money" }]} onClose={vi.fn()} onSaved={vi.fn()} />);
  await user.type(screen.getByLabelText("Name"), "Keep my client");
  await user.type(screen.getByLabelText("Amount"), "12345.67");
  await user.click(screen.getByRole("button", { name: "Save", exact: true }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Name unavailable");
  expect(screen.getByLabelText("Name")).toHaveValue("Keep my client");
  expect(api.post).toHaveBeenCalledWith("/clients", { name: "Keep my client", amount: "12345.67" });
});

test("searchable references request bounded pages and preserve selected IDs", async () => {
  api.get.mockResolvedValue({ data: { items: [{ id: 1, name: "Example" }], total: 51 }, headers: {} });
  const onChange = vi.fn();
  const user = userEvent.setup();
  render(<SearchSelect label="Client" endpoint="/clients" value="42" onChange={onChange} />);
  expect(screen.getByLabelText("Client", { exact: true })).toHaveValue("42");
  await screen.findByText("Example");
  await user.click(screen.getByRole("button", { name: "More options" }));
  await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/clients", { params: { search: "", offset: 25, limit: 25 } }));
  await user.selectOptions(screen.getByLabelText("Client", { exact: true }), "1");
  expect(onChange).toHaveBeenCalledWith("1");
});
