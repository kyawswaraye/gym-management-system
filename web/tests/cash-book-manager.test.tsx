import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  adjustCashSession,
  deleteCashSession,
  getCashSession,
  listCashSessions,
  listCashTransactions,
  openCashSession,
  reconcileCashSession,
} from "@/features/finance/client";
import { CashBookManager } from "@/features/finance/cash-book-manager";
import { OperationError } from "@/features/operations/client";
import type { CashSession } from "@/types/api";

vi.mock("@/features/finance/client", () => ({
  adjustCashSession: vi.fn(),
  deleteCashSession: vi.fn(),
  getCashSession: vi.fn(),
  listCashSessions: vi.fn(),
  listCashTransactions: vi.fn(),
  openCashSession: vi.fn(),
  reconcileCashSession: vi.fn(),
}));

const SESSION_ID = "11111111-1111-4111-8111-111111111111";

function session(overrides: Partial<CashSession> = {}): CashSession {
  return {
    id: SESSION_ID,
    business_date: "2026-10-18",
    register_code: "FRONT",
    currency: "THB",
    opening_cash: "100.00",
    cash_sales: "0.00",
    cash_expenses: "0.00",
    manual_net: "0.00",
    expected_closing: "100.00",
    actual_closing: null,
    difference: null,
    difference_reason: "",
    status: "OPEN",
    opened_by_membership_id: "22222222-2222-4222-8222-222222222222",
    closed_by_membership_id: null,
    closed_at: null,
    created_at: "2026-10-18T01:00:00Z",
    deletable: false,
    ...overrides,
  };
}

function renderBook(
  canAdjust = false,
  roles: readonly string[] = [],
  membershipId = "",
) {
  return render(
    <CashBookManager
      canAdjust={canAdjust}
      canOpen
      canReconcile
      currency="THB"
      defaultDate="2026-10-18"
      membershipId={membershipId}
      roles={roles}
    />,
  );
}

describe("cash book", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(listCashTransactions).mockResolvedValue({
      data: [],
      meta: { has_more: false, next_after: null },
    });
    vi.mocked(getCashSession).mockResolvedValue(session());
  });

  it("pages with the server cursor and hides adjustment without permission", async () => {
    vi.mocked(listCashSessions)
      .mockResolvedValueOnce({
        data: [session()],
        meta: { has_more: true, next_after: "cursor-2" },
      })
      .mockResolvedValueOnce({
        data: [
          session({
            id: "33333333-3333-4333-8333-333333333333",
            register_code: "SAFE",
          }),
        ],
        meta: { has_more: false, next_after: null },
      });
    renderBook(false);
    expect(await screen.findByRole("button", { name: "FRONT" })).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Next page" }));
    await screen.findByRole("button", { name: "SAFE" });
    expect(
      screen.queryByRole("button", { name: "FRONT" }),
    ).not.toBeInTheDocument();
    expect(vi.mocked(listCashSessions).mock.calls[1]?.[0]).toMatchObject({
      after: "cursor-2",
    });
    fireEvent.click(screen.getByRole("button", { name: "SAFE" }));
    expect(
      screen.queryByRole("button", { name: "Manual adjustment" }),
    ).not.toBeInTheDocument();
  });

  it("lets a manager who is also reception adjust a till the owner opened", async () => {
    vi.mocked(listCashSessions).mockResolvedValue({
      data: [session()],
      meta: { has_more: false, next_after: null },
    });
    renderBook(
      true,
      ["MANAGER", "RECEPTIONIST"],
      "99999999-9999-4999-8999-999999999999",
    );
    fireEvent.click(await screen.findByRole("button", { name: "FRONT" }));
    expect(
      await screen.findByRole("button", { name: "Manual adjustment" }),
    ).toBeVisible();
  });

  it("lets a manager who is also reception close a till the owner opened", async () => {
    vi.mocked(listCashSessions).mockResolvedValue({
      data: [session()],
      meta: { has_more: false, next_after: null },
    });
    renderBook(
      false,
      ["MANAGER", "RECEPTIONIST"],
      "99999999-9999-4999-8999-999999999999",
    );
    fireEvent.click(await screen.findByRole("button", { name: "FRONT" }));
    expect(
      await screen.findByRole("button", { name: "Reconcile and close" }),
    ).toBeVisible();
  });

  it("keeps close on the receptionist's own till", async () => {
    vi.mocked(listCashSessions).mockResolvedValue({
      data: [session()],
      meta: { has_more: false, next_after: null },
    });
    renderBook(false, ["RECEPTIONIST"], "99999999-9999-4999-8999-999999999999");
    fireEvent.click(await screen.findByRole("button", { name: "FRONT" }));
    expect(
      screen.queryByRole("button", { name: "Reconcile and close" }),
    ).not.toBeInTheDocument();
  });

  it("opens a session with an exact body and confirms a close without sending totals", async () => {
    vi.mocked(listCashSessions).mockResolvedValue({
      data: [session()],
      meta: { has_more: false, next_after: null },
    });
    vi.mocked(openCashSession).mockResolvedValue({
      session: session(),
      transactions: [],
    });
    vi.mocked(reconcileCashSession).mockResolvedValue({
      session: session({
        status: "CLOSED",
        actual_closing: "90.00",
        difference: "-10.00",
      }),
      transactions: [],
    });
    renderBook(true);
    fireEvent.click(screen.getByRole("button", { name: "Open session" }));
    const openDialog = screen.getByRole("dialog", { name: "Open session" });
    fireEvent.change(
      within(openDialog).getByRole("textbox", { name: "Opening cash (THB)" }),
      {
        target: { value: "50" },
      },
    );
    fireEvent.click(
      within(openDialog).getByRole("button", { name: "Open session" }),
    );
    await waitFor(() => {
      expect(openCashSession).toHaveBeenCalledWith({
        business_date: "2026-10-18",
        opening_cash: "50.00",
      });
    });
    fireEvent.click(await screen.findByRole("button", { name: "FRONT" }));
    fireEvent.click(
      await screen.findByRole("button", { name: "Manual adjustment" }),
    );
    expect(
      screen.getByRole("heading", { name: "Manual adjustment" }),
    ).toBeVisible();
    fireEvent.click(
      await screen.findByRole("button", { name: "Reconcile and close" }),
    );
    fireEvent.change(screen.getByRole("textbox", { name: "Actual closing" }), {
      target: { value: "90.00" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Confirm close" }));
    expect(reconcileCashSession).not.toHaveBeenCalled();
    fireEvent.change(
      screen.getByRole("textbox", { name: /Difference reason/ }),
      {
        target: { value: "Drawer was short" },
      },
    );
    fireEvent.click(screen.getByRole("button", { name: "Confirm close" }));
    await waitFor(() => {
      expect(reconcileCashSession).toHaveBeenCalledWith(SESSION_ID, {
        actual_closing: "90.00",
        difference_reason: "Drawer was short",
      });
    });
  });

  it("selects the open main register when opening is rejected", async () => {
    vi.mocked(listCashSessions).mockResolvedValue({
      data: [session({ register_code: "MAIN" })],
      meta: { has_more: false, next_after: null },
    });
    vi.mocked(openCashSession).mockRejectedValue(
      new OperationError(
        "This register already has an open session. Close it before opening another.",
        {},
        "FINANCE_STATE_CONFLICT",
      ),
    );
    renderBook();
    expect(await screen.findByRole("button", { name: "MAIN" })).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Open session" }));
    const openDialog = screen.getByRole("dialog", { name: "Open session" });
    fireEvent.change(
      within(openDialog).getByRole("textbox", { name: "Opening cash (THB)" }),
      { target: { value: "10.00" } },
    );
    fireEvent.click(
      within(openDialog).getByRole("button", { name: "Open session" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This register already has an open session. Close it before opening another.",
    );
    expect(screen.getByRole("button", { name: "MAIN" })).toHaveAttribute(
      "aria-current",
      "true",
    );
  });

  it("deletes a closed cash day and the records on it", async () => {
    vi.mocked(listCashSessions).mockResolvedValue({
      data: [
        session({
          status: "CLOSED",
          deletable: true,
          register_code: "MAIN",
          business_date: "2026-12-04",
          expected_closing: "500.00",
          actual_closing: "500.00",
          difference: "0.00",
          closed_at: "2026-12-04T12:00:00Z",
          closed_by_membership_id: "22222222-2222-4222-8222-222222222222",
        }),
      ],
      meta: { has_more: false, next_after: null },
    });
    vi.mocked(deleteCashSession).mockResolvedValue({ id: SESSION_ID });
    renderBook();
    fireEvent.click(
      await screen.findByRole("button", {
        name: "Delete cash day MAIN 04-12-2026",
      }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Delete this cash day?",
    });
    expect(
      within(dialog).getByText(
        "This removes the cash day and the payments, receipts, expenses, and till movements recorded on it.",
      ),
    ).toBeVisible();
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Delete cash day" }),
    );
    await waitFor(() => {
      expect(deleteCashSession).toHaveBeenCalledWith(SESSION_ID);
    });
  });

  it("shows the server error", async () => {
    vi.mocked(listCashSessions).mockRejectedValue(
      new OperationError("The cash book is unavailable."),
    );
    renderBook();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The cash book is unavailable.",
    );
  });
});
