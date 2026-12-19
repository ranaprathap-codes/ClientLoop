import { test, expect } from "@playwright/test";

test("guests can explore saved evidence without a session or any API calls", async ({
  page,
}) => {
  await page.goto("/");
  const demo = page.getByRole("link", { name: "Explore demo" });
  await expect(demo).toBeVisible();
  const requests = [];
  await page.route("**/*", (route) => {
    const req = route.request();
    if (
      ["xhr", "fetch"].includes(req.resourceType()) ||
      req.method() !== "GET"
    ) {
      requests.push(req.method() + " " + new URL(req.url()).pathname);
      return route.abort();
    }
    return route.continue();
  });
  await demo.click();
  await expect(page).toHaveURL(/\/demo$/);
  await expect(
    page.getByRole("heading", { name: "Demo workspace" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "View saved comparison" }).click();
  await expect(page.getByRole("heading", { name: "Memory off" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Memory on" })).toBeVisible();
  await expect(page.getByText("high", { exact: true })).toBeVisible();
  await expect(page.getByText("medium", { exact: true })).toBeVisible();
  await page.getByText("Draft preview").last().click();
  await expect(
    page.getByText(/Slow loading of order totals/).last(),
  ).toBeVisible();
  await page.getByRole("link", { name: "View 7 sources" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Memory explorer" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Verified fixes" }).click();
  await expect(page.getByText(/partial index/)).toBeVisible();
  await expect(page.getByText(/compound index/)).toBeVisible();
  await expect(page.getByText(/15 seconds/)).toHaveCount(0);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(requests).toEqual([]);
  await page.unroute("**/*");
  await page.getByRole("link", { name: "Exit demo" }).click();
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("a direct demo visit works with no backend and offers no write controls", async ({
  page,
}) => {
  await page.route("**/api/**", (route) => route.abort());
  await page.goto("/demo");
  await expect(page.getByText("Read-only demo", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Feedback inbox" }).click();
  await expect(page.getByText(/15 seconds/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: /analyze|sync|publish|save/i }),
  ).toHaveCount(0);
  await expect(page.getByRole("link", { name: "New feedback" })).toHaveCount(0);
});
