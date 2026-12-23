import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { listCheckIns } from "@/features/operations/client";
import { CheckInsWorkspace } from "@/features/operations/check-ins-workspace";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: vi.fn(), refresh: vi.fn() }),
}));

vi.mock("@/features/operations/client", () => ({
  OperationError: class OperationError extends Error {},
  listCheckIns: vi.fn(),
  listMemberCheckIns: vi.fn(),
  listMembers: vi.fn(),
  createCheckIn: vi.fn(),
  checkOutCheckIn: vi.fn(),
}));

describe("check-ins workspace", () => {
  afterEach(() => {
    vi.clearAllMocks();
  });

  it("shows only the desk check-in workspace", async () => {
    vi.mocked(listCheckIns).mockResolvedValue({
      data: [],
      meta: { has_more: false, next_after: null },
    });
    render(<CheckInsWorkspace canCreate canUpdate timeZone="Asia/Yangon" />);
    expect(screen.getByLabelText("Search active members")).toBeInTheDocument();
    expect(screen.queryByRole("tablist")).not.toBeInTheDocument();
    expect(screen.queryByText("QR display")).not.toBeInTheDocument();
    expect(
      await screen.findByText("Nobody is checked in."),
    ).toBeInTheDocument();
  });
});
