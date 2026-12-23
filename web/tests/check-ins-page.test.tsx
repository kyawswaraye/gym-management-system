import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import CheckInDisplayPage from "@/app/(tenant)/check-ins/display/page";
import CheckInsPage from "@/app/(tenant)/check-ins/page";
import { listCheckIns } from "@/features/operations/client";
import { requireTenantSession } from "@/lib/auth/session";
import type { CurrentUser } from "@/types/api";

vi.mock("next/navigation", () => ({
  redirect: (path: string) => {
    throw new Error(`NEXT_REDIRECT:${path}`);
  },
  useRouter: () => ({ replace: vi.fn(), refresh: vi.fn() }),
}));

vi.mock("@/lib/auth/session", () => ({
  requireTenantSession: vi.fn(),
}));

vi.mock("@/features/operations/client", () => ({
  OperationError: class OperationError extends Error {},
  listCheckIns: vi.fn(),
  listMemberCheckIns: vi.fn(),
  listMembers: vi.fn(),
  createCheckIn: vi.fn(),
  checkOutCheckIn: vi.fn(),
}));

const requireSession = vi.mocked(requireTenantSession);

function session(
  permissions: string[],
  features: string[] = ["members", "memberships"],
  roles: string[] = ["RECEPTIONIST"],
): CurrentUser {
  return {
    principal_type: "STAFF",
    permissions,
    features: features.map((code) => ({
      feature__code: code,
      limit_value: null,
    })),
    gym: {
      id: "gym-1",
      name: "Yangon Fitness",
      timezone: "Asia/Yangon",
      currency: "MMK",
    },
    gym_membership: {
      id: "membership-1",
      is_owner: roles.includes("OWNER"),
      roles,
      status: "ACTIVE",
    },
    user: { first_name: "Ada", email: "ada@example.test" },
  } as unknown as CurrentUser;
}

describe("check-ins page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(listCheckIns).mockResolvedValue({
      data: [],
      meta: { has_more: false, next_after: null },
    });
  });

  it("redirects when desk check-in access is unavailable", async () => {
    requireSession.mockResolvedValue(session(["members.view"], ["members"]));
    await expect(CheckInsPage()).rejects.toThrow("NEXT_REDIRECT:/members");

    requireSession.mockResolvedValue(
      session(["checkins.challenge.issue"], ["members", "memberships"]),
    );
    await expect(CheckInsPage()).rejects.toThrow("NEXT_REDIRECT:/dashboard");
  });

  it("shows the desk and never issues a QR code", async () => {
    requireSession.mockResolvedValue(
      session([
        "checkins.view",
        "checkins.create",
        "checkins.update",
        "checkins.challenge.issue",
      ]),
    );
    render(await CheckInsPage());
    expect(
      screen.getByRole("region", { name: "Check-ins" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Check-ins" }),
    ).toHaveAttribute("id", "check-ins-title");
    expect(
      screen.getByText(
        "Search a member, record a manual visit, and check that visit out.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
    expect(screen.queryByText("QR display")).not.toBeInTheDocument();
    expect(
      await screen.findByText("Nobody is checked in."),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Search active members")).toBeInTheDocument();
    expect(screen.queryByLabelText("Display location")).not.toBeInTheDocument();
    expect(listCheckIns).toHaveBeenCalled();
  });

  it("redirects the legacy QR route to the desk", async () => {
    requireSession.mockResolvedValue(
      session(["checkins.view", "members.view"]),
    );
    await expect(CheckInDisplayPage()).rejects.toThrow(
      "NEXT_REDIRECT:/check-ins",
    );

    requireSession.mockResolvedValue(session(["checkins.challenge.issue"]));
    await expect(CheckInDisplayPage()).rejects.toThrow(
      "NEXT_REDIRECT:/dashboard",
    );
  });
});
