// 0.5.3: Tankerkönig blocked the key for too many requests; the settings said only "errore".
// Now they say why, with Tankerkönig's words when it refused, and when it is asked again; with
// the key of Home Assistant's own integration only its sensors are used. 390×844, light and
// dark. Run by run.mjs, or alone: node sources_053_checks.mjs. All the data is made up.
import { chromium } from "playwright";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();

async function openSources(browser, fake, scheme) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
  await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector('#tabs [data-tab="map"], #install-go');
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector('#tabs [data-tab="map"]');
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#map-updated").waitFor({ state: "attached", timeout: 10000 });
  await page.click('#tabs [data-tab="overview"]'); await wait(300);
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible');
  await page.locator("#sources").scrollIntoViewIfNeeded(); await wait(500);
  return { context, page, errors };
}

const row = (page) => page.locator("#sources .srcrow", { hasText: "Tankerkönig" });

export async function sources053Checks({ browser, fake, ok, OUT }) {
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== Sources: Tankerkönig blocked, said why and when again (0.5.3), ${scheme} ==`);
    fake.reset();
    fake.station.italy = true;
    fake.station.tkHeld = "blocked";
    const { context, page, errors } = await openSources(browser, fake, scheme);
    const text = flat(await row(page).locator(".vv").textContent());
    ok(/^chiave bloccata per troppe richieste, riprovo tra 2[45] min$/.test(text), `blocked: "${text}"`);
    ok(await row(page).locator(".vv.neg").count() === 1, "in red");
    await row(page).scrollIntoViewIfNeeded(); await wait(300);
    await page.screenshot({ path: path.join(OUT, `${scheme}-0530-tankerkoenig-blocked.png`) });
    ok(!errors.length, `no errors in the page${errors.length ? `: ${errors.join(" | ")}` : ""}`);
    await context.close();
  }
  for (const [held, expected] of [["refused", /^rifiutata: «apikey not found», riprovo tra 2[45] min$/], ["ha_sensors", /^uso i sensori dell'integrazione Tankerkönig di Home Assistant \(stessa chiave\)$/]]) {
    console.log(`\n== Sources: Tankerkönig ${held} (0.5.3) ==`);
    fake.reset();
    fake.station.italy = true;
    fake.station.tkHeld = held;
    const { context, page } = await openSources(browser, fake, "light");
    const text = flat(await row(page).locator(".vv").textContent());
    ok(expected.test(text), `${held}: "${text}"`);
    ok(await row(page).locator(".vv.neg").count() === (held === "refused" ? 1 : 0), held === "refused" ? "in red" : "not in red");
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
  try { await sources053Checks({ browser, fake, ok, OUT }); } finally { await browser.close(); await fake.close(); }
  console.log(failures ? `\n${failures} FAILED` : "\nall ok");
  process.exit(failures ? 1 : 0);
}
