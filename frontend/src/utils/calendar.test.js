import { expect, test } from "vitest";
import { calendarRange, datesBetween, eventOnDay } from "./calendar";

test("month/week ranges cover boundary dates with Monday-start weeks", () => {
  expect(calendarRange("2026-02-14", "month")).toEqual({ start: "2026-01-26", end: "2026-03-01" });
  expect(calendarRange("2026-09-13", "week")).toEqual({ start: "2026-09-07", end: "2026-09-13" });
  expect(datesBetween("2028-02-28", "2028-03-01")).toEqual(["2028-02-28", "2028-02-29", "2028-03-01"]);
});

test("all-day leave respects the business timezone and exclusive ending instant", () => {
  const event = { all_day: true, starts_at: "2026-09-10T18:30:00Z", ends_at: "2026-09-13T18:30:00Z" };
  expect(eventOnDay(event, "2026-09-11", "Asia/Kolkata")).toBe(true);
  expect(eventOnDay(event, "2026-09-13", "Asia/Kolkata")).toBe(true);
  expect(eventOnDay(event, "2026-09-14", "Asia/Kolkata")).toBe(false);
});
