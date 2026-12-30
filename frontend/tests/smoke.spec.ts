import { expect, test } from "@playwright/test";

test("built page reaches the real local API and starts PixiJS", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("status")).toHaveText(/^API: connected \(engine \d+\.\d+\.\d+.*\)$/);
  await expect(page.locator("canvas")).toHaveCount(1);
  await expect(page.locator("canvas")).toHaveAttribute("width", "640");
  expect(errors).toEqual([]);
});

test("page reports disconnected when the API is unreachable", async ({ page }) => {
  await page.route("**/api/v1/**", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("status")).toHaveText("API: disconnected");
});
