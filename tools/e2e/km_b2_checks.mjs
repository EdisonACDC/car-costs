// 0.5.1b2: the km card of Spese. Since the first reading the car drove 58 km, all electric; the
// 132 km before are an estimate of the first trip. Big: only the measured km; small and grey: the
// estimate; the total of all the km on one line; This week · This month · Since always; the
// trips; the stacked chart by day; and in "Same km" how many km are measured and how many
// estimated. In the browser, against the fake Home Assistant, 390×844, light and dark.
// Run by run.mjs, or alone: node km_b2_checks.mjs. All the numbers are made up.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();
const day = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const label = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
const at = (n, h, m) => { const d = new Date(); d.setDate(d.getDate() - n); d.setHours(h, m, 0, 0); return d.toISOString(); };

export const KM_DAYS = [
  { date: day(3), ev_km: 15, petrol_km: 0, kwh: 3.3, l: 0, idle_kwh: 0.2, climate_kwh: 0.2 },
  { date: day(2), ev_km: 9, petrol_km: 0, kwh: 2.1, l: 0, idle_kwh: 0, climate_kwh: 0 },
  { date: day(1), ev_km: 22, petrol_km: 0, kwh: 4.9, l: 0, idle_kwh: 0.4, climate_kwh: 0.3 },
  { date: day(0), ev_km: 12, petrol_km: 0, kwh: 2.8, l: 0, idle_kwh: 0, climate_kwh: 0 },
];
const period = (from, ev, kwh, cost, est = 0) => ({ from, ev_km: ev, petrol_km: 0, ev_pct: 100, kwh, l: 0, cost, est_ev_km: 0, est_petrol_km: est });
export const METER = {
  ev_share_measured: true, ev_share_pct: 30.5, ev_km: 58, petrol_km: 132, km_driven: 190,
  km_measured_since: `${day(4)}T21:10:00+01:00`, ev_km_measured: 58, petrol_km_measured: 0,
  before_km: 132, before_ev_km: 0, before_petrol_km: 132, ev_kwh_100_measured: 22.3, petrol_l_100_measured: null,
  idle_kwh: 0.6, climate_kwh: 0.5, idle_week_kwh: 0.6, climate_week_kwh: 0.5, idle_week_cost: 0.29,
  km_periods: {
    week: period(day(3), 43, 9.8, 2.94),
    month: period(day(5), 58, 14.4, 4.32, 132),
    all: period(day(5), 58, 14.4, 4.32, 132),
  },
  trips: [
    { start: at(0, 8, 5), end: at(0, 8, 31), km: 12, ev_km: 12, petrol_km: 0, kwh: 2.8, l: 0, clim_kwh: 1.8, kind: "ev", cost: 0.84, from: { home: true }, to: { name: "Città B", country: "DE" }, stops: 1, drive_min: 75, approx: false,
      legs: [{ start: at(0, 8, 5), end: at(0, 8, 15), km: 5, ev_km: 5, petrol_km: 0, kwh: 1.2, l: 0 }, { start: at(0, 8, 20), end: at(0, 8, 31), km: 7, ev_km: 7, petrol_km: 0, kwh: 1.6, l: 0 }] },
    { start: at(1, 17, 40), end: at(1, 18, 2), km: 9.6, ev_km: 0, petrol_km: 0, kwh: 0, l: 0, kind: "unknown", cost: null },
    { start: at(1, 7, 50), end: at(0, 1, 20), km: 12.4, ev_km: 12.4, petrol_km: 0, kwh: 2.9, l: 0, kind: "ev", cost: 0.87, from: null, to: { home: true, country: "IT" } },
    { start: at(2, 12, 0), end: at(2, 12, 30), km: 9, ev_km: 6, petrol_km: 3, kwh: 1.4, l: 0.2, kind: "mixed", cost: 0.75 },
    { start: at(3, 9, 15), end: at(3, 10, 0), km: 21, ev_km: 0, petrol_km: 21, kwh: 0, l: 1.3, kind: "petrol", cost: 2.31 },
  ],
};

export async function kmB2Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: false });
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== km card, measured and estimated (0.5.1b2), ${scheme} ==`);
    fake.reset();
    fake.station.compare = "none";
    fake.station.kmMeter = METER;
    fake.station.kmDays = KM_DAYS;
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector("#km-split");
    await wait(500);
    const S = (n) => `${scheme}-052-${n}`;
    const text = async (sel) => flat(await page.locator(sel).first().innerText());

    // 1. on top and big: the measured km only
    ok((await text("#km-split .lbl")).toLowerCase() === `dal ${label(day(4))} (misurato)`, `«Dal ${label(day(4))} (misurato)» (${await text("#km-split .lbl")})`);
    ok(await text("#km-head") === "⚡ 58 km · ⛽ 0 km → 100 % elettrico", `the headline (${await text("#km-head")})`);
    const widths = await page.locator("#km-split .splitbar i").evaluateAll((els) => els.map((e) => e.style.width));
    ok(widths.join() === "100%,0%", `the bar: measured km only (${widths})`);
    // 2. below, small: the estimate, and the total on its own line
    ok(await text("#km-before") === "Prima delle letture (stima): ⛽ 132 km", `the estimate (${await text("#km-before")})`);
    const small = await page.locator("#km-before").evaluate((e) => parseFloat(getComputedStyle(e).fontSize));
    const big = await page.locator("#km-head").evaluate((e) => parseFloat(getComputedStyle(e).fontSize));
    ok(small < big / 1.5, `the estimate is small (${small}px vs ${big}px)`);
    ok(await text("#km-total") === "Totale da quando hai l'auto: 190 km · 31 % elettrico", `the total line (${await text("#km-total")})`);
    const pill = await text("#km-line");
    ok(pill.includes(`dal ${label(day(4))}: 100 % elettrico`) && !pill.includes("31 %"), `the pill says the measured share (${pill})`);
    await page.locator("#km-split").scrollIntoViewIfNeeded();
    await shot(page, S("1-card"));

    // 3. the three periods
    const tabs = (await page.locator("#km-tabs button").allTextContents()).map(flat);
    ok(tabs.join("|") === "Questa settimana|Questo mese|Da sempre", `three periods (${tabs.join("|")})`);
    ok(await page.locator("#km-tabs button.on").getAttribute("data-kmper") === "week", "this week first");
    ok((await text("#km-per-ev")).endsWith("43 km") && (await text("#km-per-pct")).endsWith("100 %") && (await text("#km-per-kwh")).endsWith("9,8 kWh") && (await text("#km-per-cost")).includes("2,94"), `this week: 43 km, 100 %, 9,8 kWh, 2,94 € (${await text("#km-per")})`);
    ok(!(await page.locator("#km-per-est").count()), "this week: no estimate");
    await page.click('[data-kmper="all"]');
    await wait(200);
    ok(await page.locator("#km-tabs button.on").getAttribute("data-kmper") === "all", "since always");
    ok((await text("#km-per-ev")).endsWith("58 km") && (await text("#km-per-petrol")).endsWith("0 km") && (await text("#km-per-l")).endsWith("0,0 L"), `since always: the measured km (${await text("#km-per")})`);
    ok(await text("#km-per-est") === "In più, stimati prima delle letture: ⛽ 132 km", `since always: the estimate apart (${await text("#km-per-est")})`);
    await page.locator("#km-tabs").scrollIntoViewIfNeeded();
    await shot(page, S("2-periods"));

    // 4. the trips
    const trips = page.locator("#km-trips .trip");
    ok(await trips.count() === 5, `five trips (${await trips.count()})`);
    const kinds = await trips.evaluateAll((els) => els.map((e) => e.dataset.kind));
    ok(kinds.join() === "ev,unknown,ev,mixed,petrol", `newest first (${kinds})`);
    const mixed = flat(await trips.nth(3).innerText());
    ok(mixed.includes("misto") && mixed.includes("9,0 km") && mixed.includes("1,4 kWh") && mixed.includes("0,2 L"), `a mixed trip says «misto» (${mixed})`);
    ok(flat(await trips.nth(4).innerText()).includes("benzina · 1,3 L"), "a petrol trip with its litres");
    ok(flat(await trips.nth(1).innerText()).includes("in attesa dei dati della batteria"), "a trip still waiting for the battery");
    await trips.nth(0).locator("[data-trip]").dispatchEvent("click");
    const opened = flat(await trips.nth(0).innerText());
    ok(opened.includes("Casa → Città B") && opened.includes("Guida: 1 h 15 min") && opened.includes("Soste: 1") && await trips.nth(0).locator(".leg").count() === 2, `a tapped trip shows towns, driving, stops and legs (${opened})`);
    ok(opened.includes("+ 1,8 kWh clima prima di partire"), "the climate before leaving, apart");
    const half = flat(await trips.nth(2).innerText());
    ok(half.includes("→ Casa (IT)") && !half.includes("?") && half.includes("07:50 → Oggi 01:20"), `an unknown departure is left out, another day of arrival is said (${half})`);
    await page.locator("#km-trips").scrollIntoViewIfNeeded();
    await shot(page, S("3-trips"));

    // 5. the stacked chart by day, in the charts of Spese
    await page.click('#tabs [data-tab="overview"]');
    await page.click('.seg [data-goto="charts"]');
    await page.waitForSelector("#km-by");
    ok(await page.locator("#km-by .chip.on").getAttribute("data-kmby") === "day", "km by day");
    const chart = page.locator(".chart", { hasText: "km elettrici e a benzina" });
    const bars = await chart.locator("g.tap").count();
    ok(bars === KM_DAYS.length, `a bar a day (${bars})`);
    await chart.scrollIntoViewIfNeeded();
    await shot(page, S("4-chart"));

    // 6. "Same km": how many measured, how many estimated
    fake.station.compare = null;
    await page.click('[data-tab="overview"]').catch(() => {});
    await page.reload();
    await page.waitForSelector("#vs-km");
    ok(await text("#vs-km") === "58 km misurati · 132 km stimati prima delle letture", `same km: measured and estimated (${await text("#vs-km")})`);
    await page.locator(".vs").scrollIntoViewIfNeeded();
    await shot(page, S("5-same-km"));

    ok(!errors.length, `no errors (${errors.join(" | ")})`);
    await context.close();
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await kmB2Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
}
