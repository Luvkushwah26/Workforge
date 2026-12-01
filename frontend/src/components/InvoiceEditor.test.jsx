import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import InvoiceEditor from "./InvoiceEditor";
import api from "../services/api";

vi.mock("../services/api", () => ({ default: { get: vi.fn(), post: vi.fn(), put: vi.fn() } }));
afterEach(() => vi.clearAllMocks());

it("retains invoice line values after rejection and sends decimal strings", async () => {
  api.get.mockImplementation((path) => Promise.resolve({ data: { items: path === "/finance/clients" ? [{ id: 1, name: "Synthetic client" }] : [], total: path === "/finance/clients" ? 1 : 0 } }));
  api.post.mockRejectedValueOnce({ response: { data: { detail: "Discount cannot exceed subtotal" } } }).mockResolvedValueOnce({ data: { id: 9 } });
  const saved = vi.fn();
  render(<InvoiceEditor onSaved={saved} onClose={vi.fn()} />);
  const user = userEvent.setup();
  await screen.findByRole("option", { name: "Synthetic client" });
  await user.selectOptions(screen.getByLabelText("Client", { exact: true }), "1");
  fireEvent.change(screen.getByLabelText("Issue date"), { target: { value: "2026-09-08" } });
  fireEvent.change(screen.getByLabelText("Due date"), { target: { value: "2026-09-30" } });
  await user.type(screen.getByLabelText("Description 1"), "Fractional service");
  await user.clear(screen.getByLabelText("Quantity 1")); await user.type(screen.getByLabelText("Quantity 1"), "0.333");
  await user.clear(screen.getByLabelText("Unit price 1")); await user.type(screen.getByLabelText("Unit price 1"), "0.05");
  await user.click(screen.getByRole("button", { name: "Add line item" }));
  await user.type(screen.getByLabelText("Description 2"), "Second service");
  await user.click(screen.getByRole("button", { name: "Save Draft" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Discount cannot exceed subtotal");
  expect(screen.getByLabelText("Description 1")).toHaveValue("Fractional service");
  expect(api.post.mock.calls[0][1].items[0]).toEqual({ description: "Fractional service", quantity: "0.333", unit_price: "0.05" });
  expect(typeof api.post.mock.calls[0][1].discount).toBe("string");
  await user.click(screen.getByRole("button", { name: "Remove item 2" }));
  await user.click(screen.getByRole("button", { name: "Save Draft" }));
  await waitFor(() => expect(saved).toHaveBeenCalledWith({ id: 9 }));
});
