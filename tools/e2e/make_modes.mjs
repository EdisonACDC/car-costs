// Builds docs/images/modes.png: the overview in the three modes (0.5.0b10), side by side.
// Left to right: only the spending, against the old car, against a reference car. Made-up data.
// Usage: node make_modes.mjs   (needs Playwright's Chromium)
import { chromium } from "playwright";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const IMAGES = path.resolve(here, "../../docs/images");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const fake = await startFake();
const browser = await chromium.launch();
const shots = {};

for (const [mode, dark] of [["none", false], ["old_car", true], ["reference", false]]) {
  fake.reset();
  fake.station.compare = mode === "old_car" ? null : mode;
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT" });
  await context.addInitScript(() => { localStorage.setItem("car_costs_welcome", "1"); localStorage.setItem("car_costs_start", "overview"); });
  const page = await context.newPage();
  await page.goto(`${fake.url}/host?dark=${dark ? 1 : 0}&narrow=1&lang=it`);
  await page.frameLocator("iframe").locator("#spend-hero, #ref-hero, .ring").first().waitFor({ timeout: 10000 });
  await wait(1600);
  shots[mode] = (await page.screenshot()).toString("base64");
  await context.close();
}

const img = (k) => `<img src="data:image/png;base64,${shots[k]}" style="width:290px;border-radius:34px;box-shadow:0 18px 50px rgba(0,0,0,.28)">`;
const page = await (await browser.newContext({ viewport: { width: 1060, height: 700 } })).newPage();
await page.setContent(`<body style="margin:0;padding:40px;width:980px;background:linear-gradient(135deg,#0c3b2e,#1f6f8b)"><div style="display:flex;gap:28px;justify-content:center">${["none", "old_car", "reference"].map(img).join("")}</div></body>`);
await wait(500);
await page.screenshot({ path: path.join(IMAGES, "modes.png"), fullPage: true });
console.log("wrote modes.png");
await browser.close();
await fake.close();
