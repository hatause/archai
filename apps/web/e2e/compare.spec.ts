import { test, expect } from "@playwright/test";

test("compare two revisions, retain history and prevent identical resubmission", async ({
  page,
}) => {
  await page.goto("/try", { waitUntil: "networkidle" });
  const drawings = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 820;
    canvas.height = 940;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "#343434";
    ctx.fillRect(0, 0, 820, 940);
    ctx.fillStyle = "white";
    ctx.fillRect(75, 88, 670, 755);
    for (let i = 1; i <= 70; i++)
      ctx.strokeText(
        String(i * 9),
        120 + ((i * 117) % 552),
        140 + ((i * 59) % 627),
      );
    const first = canvas.toDataURL();
    ctx.fillStyle = "#414141";
    ctx.fillRect(240, 250, 240, 50);
    return [first, canvas.toDataURL()];
  });
  const upload = (i: number) =>
    page.locator(".drop input").setInputFiles({
      name: "page.png",
      mimeType: "image/png",
      buffer: Buffer.from(drawings[i].split(",")[1], "base64"),
    });
  await upload(0);
  await page.locator(".fields .primary").click();
  await expect(page.locator(".sheet-status")).toContainText("Перспектива");
  await page.getByRole("button", { name: "Исходный снимок" }).click();
  await expect(page.locator(".mark")).toHaveCount(0);
  await page.locator(".review-actions .primary").click();
  await expect(page.locator(".fields select")).toBeDisabled();
  await upload(0);
  await page.locator(".fields .primary").click();
  await expect(page.locator(".workspace").getByRole("alert")).toContainText(
    "тот же файл",
  );
  await upload(1);
  await page.locator(".fields .primary").click();
  await expect(page.locator(".comparison table")).toBeVisible();
  const slider = page.getByRole("slider");
  await slider.press("ArrowRight");
  await expect(slider).toHaveValue("51");
  await page.getByRole("button", { name: "Рядом" }).click();
  await expect(page.locator(".beside img")).toHaveCount(2);
  await page.reload();
  await page.locator(".history .price").first().click();
  await expect(slider).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  for (const language of ["kk", "en", "ru"]) {
    await page.locator("header select").selectOption(language);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(375);
  }
});
