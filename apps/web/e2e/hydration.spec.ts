import { expect, test } from "@playwright/test";

test("extension mutations before hydration on the dark landing page", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error" && /hydrat|didn't match/i.test(msg.text()))
      errors.push(msg.text().slice(0, 240));
  });
  page.on("pageerror", (e) => errors.push(e.message));
  await page.addInitScript(() => {
    // Replay the reported root classes and Dark Reader's dynamic-theme lock.
    const observer = new MutationObserver(() => {
      if (!document.documentElement) return;
      document.documentElement.classList.add("idc0_343", "gzmwzsiv");
      if (document.querySelector('meta[name="darkreader-lock"]')) {
        observer.disconnect();
        return;
      }
      for (const el of document.querySelectorAll<SVGElement>(
        "svg [stroke], svg[stroke]",
      )) {
        if (el.hasAttribute("data-darkreader-inline-stroke")) continue;
        el.setAttribute("data-darkreader-inline-stroke", "");
        el.style.setProperty("--darkreader-inline-stroke", "currentColor");
      }
    });
    observer.observe(document, { childList: true, subtree: true });
  });
  await page.goto("/", { waitUntil: "networkidle" });
  await expect(page.locator("html")).toHaveClass(/idc0_343/);
  await page.locator("header select").selectOption("kk");
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  expect(errors).toEqual([]);
  await expect(page.locator('head meta[name="darkreader-lock"]')).toHaveCount(
    1,
  );
  await expect(page.locator("[data-darkreader-inline-stroke]")).toHaveCount(0);
});
