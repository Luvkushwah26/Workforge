import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { Field, Select } from "./Fields";

test("select has an explicit label independent of option text and retains shared styling", () => {
  render(<Field label="Project"><Select className="w-auto"><option>Workspace Alpha</option></Select></Field>);
  const control = screen.getByRole("combobox", { name: "Project", exact: true });
  expect(control.labels[0].textContent).toBe("Project");
  expect(control).toHaveClass("rounded-lg", "w-auto");
});
