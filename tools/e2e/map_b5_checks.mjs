// 0.5.1b5: the map no longer waits for a slow Overpass. Vercelli with an Open Charge Map key:
// Home Assistant answers at once with MIMIT and Open Charge Map and says OpenStreetMap is still
// coming; the app shows what came, says "in arrivo: OpenStreetMap" and asks again by itself
// every 2.5 s until it has come. Never "Caricamento…" for more than 5 s. 390×844, light and
// dark. Run by run.mjs, or alone: node map_b5_checks.mjs. All the data is made up.
import { chromium } from "playwright";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export async function mapB5Checks({ browser, fake, ok, OUT }) {
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== Map: the sources one after the other (0.5.1b5), ${scheme} ==`);
    fake.reset();
    fake.station.italy = true;
    fake.station.slowOsm = 2;   // two answers without OpenStreetMap, then everything
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector('#tabs [data-tab="map"], #install-go');
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector('#tabs [data-tab="map"]');

    const started = Date.now();
    await page.click('#tabs [data-tab="map"]');
    await page.locator("#list-chargers .row").first().waitFor({ state: "attached", timeout: 5000 });
    const first = Date.now() - started;
    ok(first < 5000, `the first stations within 5 s (${first} ms)`);
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(300);
    const names = await page.locator("#list-chargers .row .t").allTextContents();
    ok(names.some((n) => n.includes("Ricarica Corso Demo")), `Open Charge Map shown before OpenStreetMap: ${names.join(", ")}`);
    const coming = (await page.locator("#map-coming").textContent().catch(() => "")) || "";
    ok(/in arrivo: OpenStreetMap/.test(coming), `the bar says what is still coming: "${coming.trim()}"`);
    ok(!(await page.locator("#mapview .empty .spin").count()), "no list stuck on Caricamento…");
    await page.screenshot({ path: path.join(OUT, `${scheme}-0515-map-coming.png`) });

    await page.waitForFunction(() => !document.querySelector("#map-coming"), null, { timeout: 12000 }).catch(() => {});
    const after = await page.locator("#list-chargers .row .t").allTextContents();
    ok(!(await page.locator("#map-coming").count()), "OpenStreetMap came: nothing more said as coming");
    ok(after.some((n) => n.includes("Ricarica Esempio")) && after.some((n) => n.includes("Ricarica Corso Demo")), `then OpenStreetMap too, by itself: ${after.length} stations`);
    const asks = fake.calls.filter((c) => c.action === "map").length;
    ok(asks >= 3 && asks <= 5, `asked again by itself until it came (${asks} asks)`);
    await wait(6000);
    const later = fake.calls.filter((c) => c.action === "map").length;
    ok(later === asks, `then no more asks (${later})`);
    await page.screenshot({ path: path.join(OUT, `${scheme}-0515-map-complete.png`) });
    ok(!errors.length, `no errors in the page${errors.length ? `: ${errors.join(" | ")}` : ""}`);
    await context.close();
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = await chromium.launch();
  try { await mapB5Checks({ browser, fake, ok, OUT }); } finally { await browser.close(); await fake.close(); }
  console.log(failures ? `\n${failures} FAILED` : "\nall ok");
  process.exit(failures ? 1 : 0);
}
