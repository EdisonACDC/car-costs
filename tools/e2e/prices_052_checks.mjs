// 0.5.2: MIMIT's day is the day of the extraction ("Estrazione del 11/12"). 0.5.2b2: in Vercelli the map said "Prezzi di 6 dic alle 08:00" on the 12th. Prices older than
// two days now say how old they are, in orange: "prezzi di 6 giorni fa", in the bar and in the
// list; yesterday's MIMIT prices (the usual) stay as before. 390×844, light and dark. Run by
// run.mjs, or alone: node prices_052_checks.mjs. All the data is made up.
import { chromium } from "playwright";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();

async function openMap(browser, fake, scheme) {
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
  await page.locator("#list-fuel .row").first().waitFor({ state: "attached", timeout: 10000 });
  return { context, page, errors };
}

export async function prices052Checks({ browser, fake, ok, OUT }) {
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== Map: prices older than two days, in orange (0.5.2b2), ${scheme} ==`);
    fake.reset();
    fake.station.italy = true;
    fake.station.priceDays = 6;
    const { context, page, errors } = await openMap(browser, fake, scheme);
    const old = page.locator("#map-updated .oldprice");
    ok(flat(await old.textContent().catch(() => "")) === "prezzi di 6 giorni fa", `the bar says how old: "${flat(await page.locator("#map-updated").textContent())}"`);
    const color = await old.evaluate((el) => getComputedStyle(el).color).catch(() => "");
    ok(color === (scheme === "light" ? "rgb(194, 65, 12)" : "rgb(251, 191, 36)"), `in orange (${color})`);
    ok(!/Prezzi di /.test(await page.locator("#map-updated").textContent()), "not the date as if it were fresh");
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(300);
    const rows = await page.locator("#list-fuel .row .oldprice").allTextContents();
    ok(rows.length > 0 && rows.every((r) => flat(r) === "prezzi di 6 giorni fa"), `and each priced station (${rows.length})`);
    await page.screenshot({ path: path.join(OUT, `${scheme}-0522-prices-old.png`) });
    ok(!errors.length, `no errors in the page${errors.length ? `: ${errors.join(" | ")}` : ""}`);
    await context.close();
  }
  console.log("\n== Map: yesterday's MIMIT prices, as usual (0.5.2b2) ==");
  fake.reset();
  fake.station.italy = true;
  fake.station.priceDays = 1;
  const { context, page } = await openMap(browser, fake, "light");
  const bar = flat(await page.locator("#map-updated").textContent());
  const d = new Date(); d.setDate(d.getDate() - 1);
  const dm = `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}`;
  ok(!(await page.locator(".oldprice").count()) && bar.startsWith(`Estrazione del ${dm}`), `yesterday's extraction, no orange (${bar})`);
  for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
  await wait(300);
  await page.screenshot({ path: path.join(OUT, "light-0522-extraction.png") });
  await context.close();
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = await chromium.launch();
  try { await prices052Checks({ browser, fake, ok, OUT }); } finally { await browser.close(); await fake.close(); }
  console.log(failures ? `\n${failures} FAILED` : "\nall ok");
  process.exit(failures ? 1 : 0);
}
