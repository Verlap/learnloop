import { expect, test } from "@playwright/test";

test("la página de inicio muestra LearnLoop", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { level: 1, name: "LearnLoop" })).toBeVisible();
});
