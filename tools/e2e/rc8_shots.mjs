// The two screenshots of 0.5.0rc8 for the PR (demo data of the fake Home Assistant, not the car's).
// Usage: node rc8_shots.mjs → docs/images/rc8-spese.png and docs/images/rc8-avanzate.png (390×844)
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";
import { overviewFirst } from "./start_page.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const IMAGES = path.resolve(here, "../../docs/images");
fs.mkdirSync(IMAGES, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const fake = await startFake();
const browser = overviewFirst(await chromium.launch());
fake.reset();
const context = await browser.newContext({
  viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT",
});
await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
const page = await context.newPage();
await page.goto(`${fake.url}/host?dark=0&narrow=1&lang=it`);
// the app is the frame of the static files; wait until its text (the car's fuel) is there
let frame = null;
for (let i = 0; i < 80 && !frame; i++) {
  const found = page.frames().find((f) => f.url().includes("car_costs_static"));
  if (found && (await found.evaluate(() => !!document.querySelector("#tabs .hero, #tabs, .v-overview")).catch(() => false))) frame = found;
  else await wait(250);
}
if (!frame) throw new Error("the app did not show the car");
await wait(1500);

await frame.locator(".v-overview").waitFor({ state: "attached", timeout: 10000 });
await wait(900);
await page.screenshot({ path: path.join(IMAGES, "rc8-spese.png") });

await frame.locator('[data-tab="settings"].gear').first().click();
await frame.locator("#rebuild").waitFor({ state: "attached", timeout: 10000 });
await frame.locator("#rebuild").scrollIntoViewIfNeeded();
await wait(700);
await page.screenshot({ path: path.join(IMAGES, "rc8-avanzate.png") });

await browser.close();
await fake.close();
console.log("wrote rc8-spese.png and rc8-avanzate.png");
