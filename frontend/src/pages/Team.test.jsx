import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import Team from "./Team";
import { deleteUser, listUsers } from "../services/users";

vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ user: { id: 1 } }) }));
vi.mock("../services/users", () => ({ deleteUser: vi.fn(), listUsers: vi.fn(), createUser: vi.fn() }));

it("shows retained-history conflicts without removing the account from the list", async () => {
  listUsers.mockResolvedValue([{ id: 2, name: "Synthetic Payer", username: "payer", email: "payer@example.test", role: "member", created_at: "2026-09-08T00:00:00Z" }]);
  deleteUser.mockRejectedValue({ response: { data: { detail: "This account has linked records or retained history and cannot be deleted" } } });
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(true);
  render(<Team />);
  await userEvent.click(await screen.findByRole("button", { name: "Remove Synthetic Payer" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("retained history");
  expect(screen.getByText("Synthetic Payer")).toBeInTheDocument();
  confirm.mockRestore();
});
