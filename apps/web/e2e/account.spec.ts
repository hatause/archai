import { test, expect } from "@playwright/test";
test("teacher creates pilot, student opts in, withdraws and signs back in", async ({
  page,
  browser,
  baseURL,
}) => {
  const second = await browser.newContext({
    baseURL,
    viewport: { width: 375, height: 812 },
  });
  const student = await second.newPage();
  for (const [target, role] of [
    [page, "teacher"],
    [student, "student"],
  ] as const) {
    await target.goto("/account", { waitUntil: "networkidle" });
    await target.locator(".options button").last().click();
    await target.locator("[name=email]").fill(role + "@example.org");
    await target.locator("input[name=password]").fill("fixture-password-only");
    await target.locator("select[name=role]").selectOption(role);
    await target.locator("form .primary").click();
    await expect(target.locator(".account .micro").first()).toContainText(
      role + "@example.org",
    );
  }
  await page.locator("[name=name]").fill("Пилот 01");
  await page.locator("form .primary").click();
  const code = await page.locator("code").innerText();
  await student.locator("[name=code]").fill(code);
  await student.locator("input[type=checkbox]").check();
  await student.locator("form .primary").click();
  await expect(student.locator(".cohort")).toContainText("Пилот 01");
  await page.reload();
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator(".cohort")).not.toContainText(
    "student@example.org",
  );
  for (const lang of ["kk", "en", "ru"]) {
    await student.locator("header select").selectOption(lang);
    await expect(student.locator("html")).toHaveAttribute("lang", lang);
    expect(
      await student.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(375);
  }
  await student.locator(".cohort button").click();
  await expect(student.locator(".cohort")).toHaveCount(0);
  await page.reload();
  await expect(page.locator(".cohort")).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(0);
  await student.getByRole("button", { name: "Выйти" }).click();
  await student.locator("[name=email]").fill("student@example.org");
  await student.locator("input[name=password]").fill("fixture-password-only");
  await student.locator("form .primary").click();
  await expect(student.locator(".account .micro").first()).toContainText(
    "student@example.org",
  );
  await second.close();
});
