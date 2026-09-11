import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, test, vi } from "vitest";
import Login from "./Login";
import Sidebar from "../components/Sidebar";
import FinanceDetail from "./FinanceDetail";
import api from "../services/api";

vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ user: { id: 7, name: "Reviewer", role: "admin" }, can: () => true, login: vi.fn(), logout: vi.fn() }) }));
vi.mock("../services/api", () => ({ default: { get: vi.fn() } }));

test("login and navigation display the public product name", () => {
  render(<MemoryRouter><Login /><Sidebar /></MemoryRouter>);
  expect(screen.getByRole("heading", { name: "Guru GlobalHQ", exact: true })).toBeInTheDocument();
  expect(screen.getAllByText("Guru GlobalHQ", { exact: true })).toHaveLength(2);
});

test("invoice branding preserves the historical issuer and monetary representation", async () => {
  api.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith("/invoices/") ? {
    id: 1, number: "INV-SYNTHETIC", issuer_snapshot: null, client_snapshot: { name: "Synthetic client" },
    state: "issued", status: "issued", currency: "INR", issue_date: "2026-09-01", due_date: "2026-09-30",
    items: [{ id: 1, description: "Unchanged service", quantity: "1.000", unit_price: "12.34", amount: "12.34" }],
    subtotal: "12.34", discount: "0.00", tax_rate: "0.00", tax: "0.00", total: "12.34", paid: "0.00", outstanding: "12.34",
  } : { items: [], total: 0 } }));
  render(<MemoryRouter><FinanceDetail kind="invoices" /></MemoryRouter>);
  expect(await screen.findByText("Generated with Guru GlobalHQ")).toBeInTheDocument();
  expect(screen.getByText("Issued by", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("WorkForge", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("Unchanged service")).toBeInTheDocument();
  expect(screen.getAllByText("INR 12.34").length).toBeGreaterThan(0);
});
