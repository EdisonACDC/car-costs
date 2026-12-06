// 0.5.0rc3: electric and petrol km MEASURED from the car's readings: the ⚡/⛽ bar with "measured
// since", the estimate for the km before (made once), "This month electric only 🎉", "Climate and
// stops", the km charts by day/week/month, and charges below 1 kWh "to check". In the browser,
// against the fake Home Assistant. Run by run.mjs, or alone: node rc3_checks.mjs.
// All the numbers are made up.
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

/** Three days all electric, with the battery down standing (climate in the morning). */
const KM_DAYS = [
  { date: day(2), ev_km: 18, petrol_km: 0, kwh: 8.47, l: 0, idle_kwh: 0.59, climate_kwh: 0.59 },
  { date: day(1), ev_km: 22, petrol_km: 0, kwh: 12.02, l: 0, idle_kwh: 0.99, climate_kwh: 0.59 },
  { date: day(0), ev_km: 13, petrol_km: 0, kwh: 10.64, l: 0, idle_kwh: 0, climate_kwh: 0 },
];
const METER = (month) => ({
  ev_share_measured: true, ev_share_pct: 65.2, ev_km: 129.1, petrol_km: 68.9,
  km_measured_since: `${day(3)}T22:24:00+01:00`, ev_km_measured: 53, petrol_km_measured: 0,
  before_km: 145, before_ev_km: 76.1, before_petrol_km: 68.9, ev_kwh_100_measured: 58.8, petrol_l_100_measured: null,
  idle_kwh: 1.58, climate_kwh: 1.18, idle_week_kwh: 3.2, idle_week_cost: 1.57, ...month,
});

export async function rc3Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: true });
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== km measured (0.5.0rc3), ${scheme} ==`);
    fake.reset();
    fake.station.kmMeter = METER({ month_ev_km: 53, month_petrol_km: 0 });
    fake.station.kmDays = KM_DAYS;
    fake.addEntry({ id: "c3c3c3c3c3a1", kind: "charge", date: day(1), created: new Date().toISOString(), kwh: 0.44, total_cost: 0.22, location: "public", station: null, source: "auto", check: "small", image: null, has_image: false });
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector(".hero");
    await wait(600);
    const S = (n) => `${scheme}-41${n}`;

    // 1. the overview: the bar, since when, the estimate before, the climate
    await page.waitForSelector("#km-split");
    const split = flat(await page.locator("#km-split").innerText());
    ok(split.toLowerCase().includes("198 km misurati"), `the km in all (${split.slice(0, 40)})`);
    ok(flat(await page.locator("#km-ev").innerText()) === "⚡ 129 km · 65 %" && flat(await page.locator("#km-petrol").innerText()) === "⛽ 69 km · 35 %", "⚡ 129 km · 65 % and ⛽ 69 km · 35 %");
    const widths = await page.locator("#km-split .splitbar i").evaluateAll((els) => els.map((e) => e.style.width));
    ok(widths.join() === "65%,35%", `the bar is 65/35 (${widths})`);
    ok(flat(await page.locator("#km-since").innerText()) === `misurato dal ${label(day(3))}`, `measured since (${flat(await page.locator("#km-since").innerText())})`);
    ok(flat(await page.locator("#km-before").innerText()) === "prima delle letture dell'auto: ~69 km benzina / ~76 km elettrici (stima)", "the estimate before the first reading");
    ok(flat(await page.locator("#km-idle").innerText()) === "Perdite da fermo: 3,2 kWh questa settimana", `climate and stops (${flat(await page.locator("#km-idle").innerText())})`);
    ok(flat(await page.locator("#km-per100").innerText()).includes("58,8 kWh/100 km elettrici"), "the real kWh/100 km");
    // 2. this month: electric only
    ok(flat(await page.locator("#km-month-ev").innerText()) === "Questo mese solo in elettrico 🎉", "«Questo mese solo in elettrico 🎉»");
    await page.locator("#km-split").scrollIntoViewIfNeeded();
    await shot(page, S("1-overview"));

    // 3. a charge of 0.44 kWh: "da controllare", and why in its detail
    await page.click('[data-tab="log"]');
    await wait(400);
    const small = page.locator('[data-open="c3c3c3c3c3a1"]');
    ok(flat(await small.locator(".waitbadge.check").innerText()) === "da controllare", "0,44 kWh is «da controllare» in the list");
    await small.click();
    await page.waitForSelector(".sheet.in #d_small");
    ok(flat(await page.locator("#d_small").innerText()).startsWith("Meno di 1 kWh"), "its detail says why");
    await shot(page, S("2-small"));
    await page.keyboard.press("Escape");
    await page.waitForSelector(".sheet", { state: "detached", timeout: 10000 }).catch(() => {});
    await wait(300);

    // 4. the charts: km by day, then week and month; kWh/100 km; climate and stops
    await page.click('#tabs [data-tab="overview"]'); await page.click('.seg [data-goto="charts"]');
    await page.waitForSelector("#km-by");
    ok(await page.locator("#km-by .chip.on").getAttribute("data-kmby") === "day", "km by day first");
    const cards = (await page.locator(".chart .lbl").allTextContents()).map(flat);
    ok(cards.includes("km elettrici e a benzina") && cards.includes("Consumo reale") && cards.includes("Clima e soste (kWh da fermo)"), `the three km charts (${cards.join(" | ")})`);
    const kmChart = page.locator(".chart", { hasText: "km elettrici e a benzina" });
    const tips = await kmChart.locator("g.tap").evaluateAll((els) => els.map((e) => e.dataset.tip));
    ok(tips.length === 3 && tips[1].includes("km elettrici 22 km") && tips[1].includes("km a benzina 0 km"), `a bar a day (${tips[1]})`);
    await kmChart.scrollIntoViewIfNeeded();
    await shot(page, S("3-charts"));
    await page.click('[data-kmby="month"]');
    await wait(300);
    const month = await page.locator(".chart", { hasText: "km elettrici e a benzina" }).locator("g.tap").evaluateAll((els) => els.map((e) => e.dataset.tip));
    const months = new Set(KM_DAYS.map((d) => d.date.slice(0, 7))).size;
    ok(month.length === months, `by month: ${month.length} bar(s)`);
    await page.click('[data-kmby="week"]');
    await wait(300);
    ok(await page.locator("#km-by .chip.on").getAttribute("data-kmby") === "week", "by week");
    const idle = await page.locator(".chart", { hasText: "Clima e soste" }).locator("g.tap").evaluateAll((els) => els.map((e) => e.dataset.tip));
    ok(idle.some((x) => x.includes("Clima") && x.includes("kWh")), `climate and stops in kWh (${idle[0]})`);

    // 5. a month with petrol: no 🎉, both kinds
    fake.station.kmMeter = METER({ month_ev_km: 40, month_petrol_km: 10 });
    await page.click('[data-tab="overview"]');
    await page.reload();
    await page.waitForSelector("#km-month");
    ok(!(await page.locator("#km-month-ev").count()) && flat(await page.locator("#km-month").innerText()).includes("⚡ 40 km · ⛽ 10 km"), "with petrol: ⚡ 40 km · ⛽ 10 km");
    // 6. not measured: nothing of it
    fake.station.kmMeter = null;
    await page.reload();
    await page.waitForSelector(".hero");
    await wait(300);
    ok(!(await page.locator("#km-split, #km-month").count()), "not measured: no km bar");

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
  try { await rc3Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
