// The screenshots of 0.5.1b1 for the READMEs: the map in Vercelli (charging stations from
// OpenStreetMap, petrol prices from MIMIT) and the table of what each country has. Demo data of
// the fake Home Assistant, invented.
// Usage: node v051_shots.mjs → docs/images/v051-{vercelli,fonti}.png (390×844)
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const IMAGES = path.resolve(here, "../../docs/images");
fs.mkdirSync(IMAGES, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const lang = process.argv[2] || "it";

const fake = await startFake();
fake.reset();
fake.station.italy = true;
const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: lang === "it" ? "it-IT" : "en-GB",
});
await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); localStorage.setItem("car_costs_map_layers", "chargers,fuel"); } catch { /* none */ } });
const page = await context.newPage();
await page.goto(`${fake.url}/host?dark=0&narrow=1&lang=${lang}`);
let frame = null;
for (let i = 0; i < 80 && !frame; i++) {
  const found = page.frames().find((f) => f.url().includes("car_costs_static"));
  if (found && (await found.evaluate(() => !!document.querySelector("#tabs")).catch(() => false))) frame = found;
  else await wait(250);
}
if (!frame) throw new Error("the app did not show up");
await wait(1500);
const shot = async (name) => { await wait(900); await page.screenshot({ path: path.join(IMAGES, `v051-${name}.png`) }); };

await frame.locator('#tabs [data-tab="map"]').first().click();
await frame.locator("#list-chargers .row.place").first().waitFor({ state: "attached", timeout: 15000 });
// the list half open over the map: the charging stations of OpenStreetMap, then the prices
for (let i = 0; i < 3 && await frame.locator(".mapside").getAttribute("data-state") !== "half"; i++) await frame.locator(".grip").click();
await wait(1200);
await shot("vercelli");

await frame.locator('#tabs [data-tab="overview"]').first().click();
await wait(400);
await frame.locator('[data-tab="settings"]:visible').first().click();
await frame.locator("#coverage").waitFor({ state: "attached", timeout: 10000 });
await frame.locator("#coverage").evaluate((el) => { el.scrollIntoView({ block: "start" }); document.scrollingElement.scrollBy(0, -70); });
await shot("fonti");

await browser.close();
await fake.close();
console.log("wrote v051-*.png");
