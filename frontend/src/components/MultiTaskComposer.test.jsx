import { render, screen, within, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, test, expect } from "vitest";
import MultiTaskComposer from "./MultiTaskComposer";
import { bulkCreateTasks } from "../services/tasks";

vi.mock("../services/tasks", () => ({ bulkCreateTasks: vi.fn() }));
const options = { projects: [{ id: 1, name: "Alpha" }, { id: 2, name: "Beta" }], categories: [{ id: 3, name: "Bug" }], users: [{ id: 4, name: "Alice" }, { id: 5, name: "Bob" }], onCreated: vi.fn(), onCancel: vi.fn() };

test("duplicate and remove retain independent task values and submit atomically", async () => {
  bulkCreateTasks.mockResolvedValue([]);
  const user = userEvent.setup();
  render(<MultiTaskComposer {...options} />);
  await user.type(screen.getByLabelText("Title"), "First task");
  await user.selectOptions(screen.getByLabelText("Project"), "1");
  await user.selectOptions(screen.getByLabelText("Assignee"), "4");
  await user.click(screen.getByRole("button", { name: "Duplicate task 1" }));
  const second = within(screen.getAllByRole("group")[1]);
  await user.selectOptions(second.getByLabelText("Project"), "2");
  await user.selectOptions(second.getByLabelText("Assignee"), "5");
  await user.selectOptions(second.getByLabelText("Priority"), "high");
  await user.click(screen.getByRole("button", { name: "Add another task" }));
  await user.click(screen.getByRole("button", { name: "Remove task 3" }));
  await user.click(screen.getByRole("button", { name: "Create 2 Tasks" }));
  await waitFor(() => expect(bulkCreateTasks).toHaveBeenCalledWith([
    expect.objectContaining({ project_id: 1, assigned_to: 4, priority: "medium" }),
    expect.objectContaining({ project_id: 2, assigned_to: 5, priority: "high" }),
  ]));
});

test("invalid batch retains entered values and shows row validation", async () => {
  bulkCreateTasks.mockRejectedValue({ response: { data: { detail: [{ loc: ["body", "tasks", 0, "project_id"], msg: "Missing project" }] } } });
  const user = userEvent.setup();
  render(<MultiTaskComposer {...options} />);
  await user.type(screen.getByLabelText("Title"), "Keep this task");
  await user.selectOptions(screen.getByLabelText("Project"), "1");
  await user.click(screen.getByRole("button", { name: "Create 1 Task" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Missing project");
  expect(screen.getByLabelText("Title")).toHaveValue("Keep this task");
});
