import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import Modal from "./Modal";

test("dialog exposes its name, traps focus and closes on Escape", async () => {
  const user = userEvent.setup();
  const close = vi.fn();
  render(<Modal title="Edit task" onClose={close}><button>Save</button></Modal>);
  expect(screen.getByRole("dialog", { name: "Edit task" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
  await user.tab({ shift: true });
  expect(screen.getByRole("button", { name: "Save" })).toHaveFocus();
  await user.keyboard("{Escape}");
  expect(close).toHaveBeenCalledOnce();
});
