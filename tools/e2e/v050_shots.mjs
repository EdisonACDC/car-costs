// The screenshots of 0.5.0 for the READMEs (demo data of the fake Home Assistant, invented).
// Usage: node v050_shots.mjs → docs/images/v050-{auto,spese,mappa,registro,avvisi}.png (390×844)
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";
import { POINT_PILLAR } from "./fake_car.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const IMAGES = path.resolve(here, "../../docs/images");
fs.mkdirSync(IMAGES, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const lang = process.argv[2] || "it";

const fake = await startFake();
const browser = await chromium.launch();
fake.reset();
{ // Costs: the plain demo data
  const plain = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: lang === "it" ? "it-IT" : "en-GB" });
  await plain.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
  const p = await plain.newPage();
  await p.goto(`${fake.url}/host?dark=0&narrow=1&lang=${lang}`);
  await wait(5000);
  const f = p.frames().find((x) => x.url().includes("car_costs_static"));
  await f.locator('#tabs [data-tab="overview"]').first().click();
  await wait(1500);
  await p.screenshot({ path: path.join(IMAGES, "v050-spese.png") });
  await plain.close();
}
fake.station.pointStation = true;
fake.addQr({ id: "qp1", station: "mb7", name: "Muster Markt Süd", operator: "Muster Markt GmbH", address: "Beispielweg 9, Neudorf", lat: 51.62115, lon: 10.662, evse: `${POINT_PILLAR}2*01`, point: "01", short: "CS0002 · 01", url: `https://laden.m8mit.de/start/${POINT_PILLAR}2*01`, domain: "laden.m8mit.de", warned: false, saved: new Date().toISOString() });
const context = await browser.newContext({
  viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: lang === "it" ? "it-IT" : "en-GB",
});
await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
const page = await context.newPage();
await page.goto(`${fake.url}/host?dark=0&narrow=1&lang=${lang}`);
let frame = null;
for (let i = 0; i < 80 && !frame; i++) {
  const found = page.frames().find((f) => f.url().includes("car_costs_static"));
  if (found && (await found.evaluate(() => !!document.querySelector("#tabs")).catch(() => false))) frame = found;
  else await wait(250);
}
if (!frame) throw new Error("the app did not show up");
await wait(2000);
const shot = async (name) => { await wait(900); await page.screenshot({ path: path.join(IMAGES, `v050-${name}.png`) }); };
const tab = async (name) => { await frame.locator(`#tabs [data-tab="${name}"]`).first().click(); await wait(600); };

// the arrival banner covers the car: closed if it is there
const closeBanner = async () => { const x = frame.locator("#arrival [data-later]:visible"); if (await x.count()) await x.first().click().catch(() => {}); };
await tab("car"); await closeBanner(); await shot("auto");
await tab("map");
await frame.locator('#mapview [data-place="mb7"]').waitFor({ state: "attached", timeout: 15000 });
await frame.locator('#mapview [data-place="mb7"]').evaluate((b) => b.click());
await frame.locator(".sheet.in .points").waitFor({ timeout: 10000 });
await shot("mappa");
await frame.locator(".sheet.in [data-close]").first().click().catch(() => {});
await tab("log"); await shot("registro");
await frame.locator('[data-tab="settings"].gear').first().click();
await frame.locator("#alerts h3").waitFor({ state: "attached", timeout: 10000 });
await frame.locator("#al-on").check();
await frame.locator('[data-alnotify="mobile_app_demo_anna"]').check();
await frame.locator("#al-kind").waitFor({ state: "attached" });
await frame.locator("#alerts").evaluate((el) => el.scrollIntoView({ block: "start" }));
await shot("avvisi");

await browser.close();
await fake.close();
console.log("wrote v050-*.png");
