import { chromium } from "playwright";
import { mkdir, writeFile } from "node:fs/promises";
const base = process.env.PREVIEW_URL || "http://localhost:3100",
  dir = "../../docs/screens/";
await mkdir(dir, { recursive: true });
const browser = await chromium.launch({
  args: ["--enable-unsafe-swiftshader"],
});
const metrics = {};
try {
  for (const [name, width, height] of [
    ["desktop", 1440, 900],
    ["phone", 375, 812],
  ]) {
    const page = await browser.newPage({
      viewport: { width, height },
      reducedMotion: "reduce",
    });
    page.on("pageerror", (e) => console.log(e.message.slice(0, 120)));
    page.on("console", (m) => {
      if (m.type() === "error") console.log(m.text().slice(0, 120));
    });
    await page.goto(base);
    await page.waitForLoadState("networkidle");
    await page.evaluate(() => document.fonts.ready);
    const snap = async (key) =>
      page.screenshot({ path: dir + name + "-" + key + ".png" });
    await snap("home");
    for (const lang of ["kk", "en", "ru"]) {
      await page.locator("header select").selectOption(lang);
      await page.waitForTimeout(250);
      metrics[name + "-" + lang] = await page.evaluate(() => ({
        width: document.documentElement.scrollWidth,
        lines:
          document.querySelector("h1").offsetHeight /
          parseFloat(getComputedStyle(document.querySelector("h1")).lineHeight),
      }));
      if (lang === "kk") await snap("kk");
    }
    metrics.fonts = await page.evaluate(async () => {
      const text = "әғқңөұүһі ӘҒҚҢӨҰҮҺІ",
        record = {};
      for (const font of ["Noto Sans Variable", "IBM Plex Mono"]) {
        const faces = await document.fonts.load('24px "' + font + '"', text);
        const span = document.createElement("span");
        span.style.font = '24px "' + font + '"';
        span.textContent = text;
        span.id = font.split(" ")[0];
        document.body.append(span);
        record[font] = faces.length;
      }
      return record;
    });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(150);
    const cdp = await page.context().newCDPSession(page);
    await cdp.send("DOM.enable");
    await cdp.send("CSS.enable");
    const { root } = await cdp.send("DOM.getDocument");
    for (const id of ["Noto", "IBM"]) {
      const { nodeId } = await cdp.send("DOM.querySelector", {
        nodeId: root.nodeId,
        selector: "#" + id,
      });
      metrics[id] = (
        await cdp.send("CSS.getPlatformFontsForNode", { nodeId })
      ).fonts;
    }
    await page.evaluate(() => {
      document.getElementById("Noto").remove();
      document.getElementById("IBM").remove();
    });
    for (const id of ["how", "live", "refs", "pricing"]) {
      if (id === "how") await page.locator(".walk").nth(1).click();
      await page
        .locator("#" + id)
        .evaluate((e) => e.scrollIntoView({ block: "start" }));
      await page.waitForTimeout(580);
      await page
        .locator("#" + id)
        .screenshot({ path: dir + name + "-" + id + ".png" });
    }
    await page.goto(base + "/try");
    await page.waitForLoadState("networkidle");
    await snap("workspace");
    if (name === "desktop") {
      await page.emulateMedia({ reducedMotion: "no-preference" });
      await page.goto(base);
      await page.waitForSelector(".villa");
      await page.evaluate(() => document.fonts.ready);
      for (const ms of [350, 1100, 1850, 2550, 3300, 3900]) {
        await page.evaluate(
          (t) =>
            document.getAnimations().forEach((a) => {
              a.pause();
              a.currentTime = t;
            }),
          ms,
        );
        await page
          .locator(".drawing")
          .screenshot({ path: dir + "frame-" + ms + ".png" });
      }
      await page.waitForTimeout(4100);
      await page.mouse.move(1060, 360);
      metrics.motion = await page.evaluate(
        () =>
          new Promise((resolve) => {
            const times = [],
              positions = [],
              node = document.querySelector("[data-pin]");
            function frame(t) {
              times.push(t);
              positions.push(node.getCTM().e);
              if (times.length < 120) return requestAnimationFrame(frame);
              const intervals = times
                .slice(1)
                .map((t, i) => t - times[i])
                .sort((a, b) => a - b);
              resolve({
                camera: !!document.querySelector(".camera"),
                fps: Math.round(119000 / (t - times[0])),
                p95: intervals[112],
                maxJump: Math.max(
                  ...positions
                    .slice(1)
                    .map((x, i) => Math.abs(x - positions[i])),
                ),
              });
            }
            requestAnimationFrame(frame);
          }),
      );
    }
    await page.close();
  }
  console.log(metrics);
  await writeFile(dir + "metrics.json", JSON.stringify(metrics, null, 2));
} finally {
  await browser.close();
}
