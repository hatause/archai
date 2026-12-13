import { expect, test } from "@playwright/test";
test("assessment, annotations, retention and history", async ({ page }) => {
  await page.goto("/try", { waitUntil: "networkidle" });
  await page.locator(".samples button").first().click();
  await page.locator(".fields .primary").click();
  await expect(page.locator(".mark")).toHaveCount(3);
  await page.locator(".mark button").first().focus();
  await expect(page.locator(".tip")).toBeVisible();
  await page.getByText("Сохранить фото").click();
  await expect(page.getByText("Фото сохранено")).toBeVisible();
  await page.goto("/progress");
  await expect(page.locator(".radar")).toBeVisible();
});
test("mobile languages stay in the same document", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  await page.evaluate(() => (document.body.dataset.testId = "mounted"));
  for (const l of ["kk", "en", "ru"]) {
    await page.locator("header select").selectOption(l);
    await expect(page.locator("html")).toHaveAttribute("lang", l);
    await expect(page.locator("body")).toHaveAttribute(
      "data-test-id",
      "mounted",
    );
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(375);
    await expect(page.locator(".camera")).toHaveCount(0);
  }
  await page.locator(".walk").nth(1).click();
  await expect(page.locator(".stroke")).toHaveCount(3);
  await page.locator(".signup input").fill("sample@example.org");
  await page.locator(".signup button").click();
  await expect(page.locator("#wait [role=status]")).toBeVisible();
});
test("moderation requires rights and review", async ({ page }) => {
  await page.goto("/admin", { waitUntil: "networkidle" });
  await page.getByLabel("Токен администратора").fill("e2e-only");
  await page.locator("form button").click();
  const row = page.locator(".editor").first();
  await expect(row.locator(".primary")).toBeDisabled();
  await row.locator("textarea").fill("Проверена перспектива");
  await row.locator("input[type=checkbox]").check();
  await row.locator(".primary").click();
  await expect(page.locator(".editor")).toHaveCount(1);
  await row.getByText("Отклонить").click();
  await expect(page.locator(".editor")).toHaveCount(0);
});
