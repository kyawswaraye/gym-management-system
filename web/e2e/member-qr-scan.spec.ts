import { expect, test, type Page } from "@playwright/test";

import {
  expectNoBrowserSecrets,
  memberAccount,
  ownerAccount,
  signIn,
  watchJsonResponses,
} from "./auth";

const API_URL =
  process.env.DJANGO_API_URL ??
  `http://127.0.0.1:${process.env.E2E_API_PORT ?? "8010"}`;

test("desk check-in lets a linked member check out and rejects QR scan", async ({
  page,
  playwright,
}) => {
  const member = memberAccount();
  const assertResponses = watchJsonResponses(page, [member.password]);
  const browserCalls: string[] = [];
  page.on("request", (request) => {
    const url = request.url();
    if (
      url.includes("/member-auth/") ||
      url.includes("/member/check-ins/scan") ||
      url.includes("/check-in-challenges")
    ) {
      browserCalls.push(url);
    }
  });
  await signIn(page, ownerAccount);

  await page
    .getByRole("navigation", { name: "Primary" })
    .getByRole("link", { name: "Check-ins", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Check-ins", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("tab", { name: "QR display", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("heading", { name: "Onsite check-in code", exact: true }),
  ).toHaveCount(0);

  await page
    .getByLabel("Search active members", { exact: true })
    .fill("E2Escan");
  const selectMember = page
    .getByRole("list", { name: "Matching members" })
    .getByRole("button", {
      name: /E2Escan Visitor \(MEM-\d+\)/,
    });
  await expect(selectMember).toBeVisible();
  await selectMember.click();
  await page.getByRole("button", { name: "Check in", exact: true }).click();
  const checkIn = page.getByRole("dialog", { name: "Check in" });
  await checkIn.getByLabel("Note", { exact: true }).fill("E2E desk visit");
  await checkIn.getByRole("button", { name: "Check in", exact: true }).click();
  await expect(page.getByText("Checked in.", { exact: true })).toBeVisible();
  const openVisits = page.getByRole("region", {
    name: "Currently checked in",
  });
  await expect(openVisits).toContainText(/E2Escan Visitor \(MEM-\d+\) · Open/);

  const mobile = await playwright.request.newContext({ baseURL: API_URL });
  try {
    const login = await mobile.post("/api/v1/member-auth/login/", {
      data: { email: member.email, password: member.password },
    });
    const loginBody = await login.text();
    expect(login.ok(), loginBody).toBeTruthy();
    const session = responseData(JSON.parse(loginBody));
    const access = stringField(session, "access_token");
    const refresh = stringField(session, "refresh_token");

    const scan = await mobile.post("/api/v1/member/check-ins/scan/", {
      headers: { Authorization: `Bearer ${access}` },
      data: { payload: "gms-checkin:v1:abcdefghijklmnopqrstuvwxyz0123456789" },
    });
    const scanBody = await scan.text();
    expect(scan.status(), scanBody).toBe(403);
    expect(JSON.parse(scanBody).error.code).toBe("CHECK_IN_QR_DISABLED");
    expect(scanBody).toContain("Check in at the front desk.");

    const dashboard = await mobile.get("/api/v1/member/dashboard/", {
      headers: { Authorization: `Bearer ${access}` },
    });
    const dashboardBody = await dashboard.text();
    expect(dashboard.ok(), dashboardBody).toBeTruthy();
    const summary = responseData(JSON.parse(dashboardBody)).check_in_summary;
    if (typeof summary !== "object" || summary === null) {
      throw new Error("The member dashboard omitted check-in summary.");
    }
    const openVisitId = (summary as { open_check_in_id?: unknown })
      .open_check_in_id;
    if (typeof openVisitId !== "string" || openVisitId.length === 0) {
      throw new Error("The desk visit was not open for the linked member.");
    }

    const checkout = await mobile.post(
      `/api/v1/member/check-ins/${openVisitId}/check-out/`,
      {
        headers: { Authorization: `Bearer ${access}` },
        data: {},
      },
    );
    const checkoutBody = await checkout.text();
    expect(checkout.ok(), checkoutBody).toBeTruthy();
    expect(responseData(JSON.parse(checkoutBody)).status).toBe("CHECKED_OUT");

    await page.reload();
    await expect(openVisits).toContainText("Nobody is checked in.");

    const logout = await mobile.post("/api/v1/member-auth/logout/", {
      data: { refresh_token: refresh },
    });
    expect(logout.status()).toBe(204);
    const replay = await mobile.post("/api/v1/member-auth/refresh/", {
      data: { refresh_token: refresh },
    });
    expect(replay.status()).toBe(401);

    await expectNoMemberSessionLeak(page, [access, refresh, member.password]);
    const jar = await mobile.storageState();
    const stored = JSON.stringify(jar);
    expect(stored).not.toContain(access);
    expect(stored).not.toContain(refresh);
  } finally {
    await mobile.dispose();
  }
  expect(browserCalls).toEqual([]);
  await assertResponses();
});

function responseData(payload: unknown): Record<string, unknown> {
  if (typeof payload !== "object" || payload === null || !("data" in payload)) {
    throw new Error("The API response did not include a data object.");
  }
  const data = payload.data;
  if (typeof data !== "object" || data === null) {
    throw new Error("The API response data was empty.");
  }
  return data as Record<string, unknown>;
}

function stringField(data: Record<string, unknown>, key: string): string {
  const value = data[key];
  if (typeof value !== "string" || value.length === 0) {
    throw new Error(`The member session omitted ${key}.`);
  }
  return value;
}

async function expectNoMemberSessionLeak(
  page: Page,
  secrets: string[],
): Promise<void> {
  const storage = await page.evaluate(() => ({
    local: Object.entries(window.localStorage),
    session: Object.entries(window.sessionStorage),
    cookie: document.cookie,
  }));
  const rendered = JSON.stringify(storage);
  for (const secret of secrets) {
    expect(rendered.includes(secret)).toBe(false);
  }
  const cookies = await page.context().cookies();
  const cookieText = cookies.map((cookie) => cookie.value).join("\n");
  for (const secret of secrets) {
    expect(cookieText.includes(secret)).toBe(false);
  }
  await expectNoBrowserSecrets(page, secrets);
}
