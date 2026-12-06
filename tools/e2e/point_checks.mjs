// 0.5.0b8: the charge points of a station (AC and DC), chosen by their code. In the browser, against
// the fake Home Assistant. Run by run.mjs, or alone: node point_checks.mjs
//
// The station is made up: two pillars, each with a CCS cable (DC 50 kW) and a Type 2 socket (AC 22 kW);
// the car takes 11 kW AC and 50 kW DC. IDs and links are made up too.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import { savedHas } from "./saved_screen.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";
import { POINT_PILLAR } from "./fake_car.mjs";
import { fakeCamera } from "./qr_checks.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const POINT_LINK = `https://laden.m8mit.de/start/${POINT_PILLAR}2*01`;
const OTHER_POINT = `https://laden.m8mit.de/start/${POINT_PILLAR}1*01`;
const PILLAR_LINK = `https://laden.m8mit.de/start/${POINT_PILLAR}2`;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();

export async function pointChecks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const toastHas = (page, text, timeout = 15000) => page.waitForFunction((t) => document.querySelector("#toast.in")?.textContent.includes(t), text, { timeout }).then(() => true, () => false);
  const used = () => fake.calls.filter((c) => c.service === "set_charge_point").map((c) => c.data.evse);
  const lastSave = () => fake.calls.filter((c) => c.service === "save_charge_qr").at(-1)?.data;

  async function open(scheme) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    await context.addInitScript(fakeCamera);
    await context.route("https://laden.m8mit.de/**", (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<h1>Pagina dell'operatore</h1>" }));
    const page = await context.newPage();
    const errors = [];
    page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(`${m.type()}: ${m.text()}`); });
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector(".hero");
    return { context, page, errors };
  }
  async function quiet(page) {
    await page.waitForFunction(() => !document.querySelector("#toast.in"), null, { timeout: 6000 }).catch(() => {});
    await wait(250);
  }
  async function mapList(page) {
    await page.click('#tabs [data-tab="map"]');
    await page.locator(".mapside[data-state]").waitFor({ timeout: 15000 });
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(400);
  }
  async function stationSheet(page) {
    await page.click('#mapview [data-place="mb7"]');
    await page.waitForSelector(".sheet.in .points");
  }
  const rows = (page) => page.$$eval(".sheet.in .prow", (els) => els.map((e) => e.textContent.replace(/\s+/g, " ").trim()));

  for (const scheme of ["light", "dark"]) {
    console.log(`\n== Charge points AC/DC, ${scheme} ==`);
    fake.reset();
    fake.station.pointStation = true;
    fake.addQr({ id: "qp1", station: "mb7", name: "Muster Markt Süd", operator: "Muster Markt GmbH", address: "Beispielweg 9, Neudorf", lat: 51.62115, lon: 10.662, evse: `${POINT_PILLAR}2*01`, point: "01", short: "CS0002 · 01", url: POINT_LINK, domain: "laden.m8mit.de", warned: false, saved: new Date().toISOString() });
    const { context, page, errors } = await open(scheme);
    const S = (n) => `${scheme}-14${n}`;

    // 1. arrival: the usual point first, with its own button
    await page.waitForSelector("#arrival .btn.pay", { timeout: 10000 });
    const banner = flat(await page.locator("#arrival").innerText());
    const first = flat(await page.locator("#arrival .btn.pay").first().innerText());
    ok(first.includes("CS0002 · 01 CCS"), `banner: "⚡ CS0002 · 01 CCS" first (${banner})`);
    await quiet(page);
    await shot(page, S("1-arrival"));
    const [operator] = await Promise.all([context.waitForEvent("page"), page.locator("#arrival .btn.pay").first().click()]);
    await operator.waitForLoadState().catch(() => {});
    ok(decodeURI(operator.url()) === POINT_LINK, `"Avvia e paga" of the point opens its link (${decodeURI(operator.url())})`);
    await operator.close();
    await page.waitForFunction(() => true);
    await wait(300);
    ok(used().at(-1) === `${POINT_PILLAR}2*01`, `the point used is kept for the charge (${used().join(", ")})`);

    // 2. the station's sheet: DC and AC, codes, power for the car, state, price, QR, time to 80 %
    await mapList(page);
    await stationSheet(page);
    const groups = await page.$$eval(".sheet.in .pgroup", (els) => els.map((e) => e.dataset.group));
    ok(groups.join() === "dc,ac", `two groups, DC first (${groups.join()})`);
    const heads = flat(await page.locator(".sheet.in .points").textContent());
    ok(heads.includes("⚡ DC veloce") && heads.includes("🔌 AC"), "group titles \"⚡ DC veloce\" and \"🔌 AC\"");
    const list = await rows(page);
    const codes = await page.$$eval(".sheet.in .pcode", (els) => els.map((e) => e.textContent.trim()));
    ok(codes.join(" | ") === "CS0002 · 01 | CS0001 · 01 | CS0001 · 02 | CS0002 · 02", `codes as on the sticker, compatible and free first (${codes.join(" | ")})`);
    ok(list[0].includes("CCS · 50 kW") && list[0].includes("🟢 libero") && list[0].includes("0,49 €/kWh") && list[0].includes("QR ✓") && list[0].includes("Avvia e paga"), `CS0002 · 01: CCS, 50 kW, free, price, QR ✓, Avvia e paga (${list[0]})`);
    ok(list[0].includes("≈ 15 min per arrivare all'80 %"), "the time to 80 % at that point");
    ok(list[0].includes("💶 0,49"), "what I paid at that point");
    ok(list[1].includes("🔴 occupato") && list[1].includes("QR –") && list[1].includes("Scansiona QR"), `CS0001 · 01: busy, no QR, "Scansiona QR" (${list[1]})`);
    ok(list[3].includes("Type 2 · 22 kW (per te 11 kW)"), `Type 2: 22 kW, 11 for this car (${list[3]})`);
    const sheetText = flat(await page.locator(".sheet.in").innerText());
    ok(/Ultima volta: CS0002 · 01 il \d\d\/\d\d, 0,49 €\/kWh/.test(sheetText), "the station says the point I used last, when and its price");
    await shot(page, S("2-points"));

    // 3. scanning at a point: the QR goes to the point its code names
    await page.locator(".sheet.in .prow", { hasText: "CS0001 · 01" }).locator("[data-scan-point]").click();
    await page.waitForSelector(".sheet.in #qr-video");
    await page.evaluate((t) => { window.__qrText = t; }, OTHER_POINT);
    ok(await savedHas(page, "CS0001 · 01 · CCS 50 kW"), "\"✓ QR salvato – … · CS0001 · 01 · CCS 50 kW\"");
    ok((lastSave()?.evse || []).includes(`${POINT_PILLAR}1*01`), "the points' IDs go along, so the QR finds its point");
    await quiet(page);

    // 4. that point now starts by itself
    await wait(800);   // the map asks Home Assistant again
    await stationSheet(page);
    const row = page.locator(".sheet.in .prow", { hasText: "CS0001 · 01" });
    ok(await row.locator(".btn.pay").count() === 1, "CS0001 · 01 has its own \"Avvia e paga\" now");
    const [second] = await Promise.all([context.waitForEvent("page"), row.locator(".btn.pay").click()]);
    await second.waitForLoadState().catch(() => {});
    ok(decodeURI(second.url()) === OTHER_POINT, "…which opens that point's link");
    await second.close();
    await wait(300);
    ok(used().at(-1) === `${POINT_PILLAR}1*01`, "…and the point is kept");
    await page.click(".sheet.in [data-close]"); await wait(450);

    // 5. the filter "Compatibili con la mia auto"
    ok(await page.locator('#mapview [data-place="mb8"]').count() === 1, "a CHAdeMO-only station is listed without the filter");
    await page.click("[data-filters]");
    await page.waitForSelector(".filtersheet");
    const choices = flat(await page.locator(".filtersheet #f-only").innerText());
    ok(choices.includes("Compatibili con la mia auto") && !choices.includes("Solo AC"), `"Solo AC" is now "Compatibili con la mia auto" (${choices})`);
    await page.click('.filtersheet [data-only="fit"]');
    await page.click("#f-apply");
    await wait(500);
    ok(await page.locator('#mapview [data-place="mb8"]').count() === 0 && await page.locator('#mapview [data-place="mb7"]').count() === 1, "with it: the CHAdeMO-only station is gone, the CCS/Type 2 one stays");
    ok(flat(await page.locator(".pills").first().textContent()).includes("Compatibili con la mia auto"), "the line under the search says so");
    await shot(page, S("3-filter"));

    const bad = errors.filter((e) => !/favicon|ERR_|tile|Failed to load resource/i.test(e));
    ok(bad.length === 0, `points ${scheme}: no console errors${bad.length ? " " + bad.join(" | ") : ""}`);
    await context.close();
  }

  // a QR of the whole pillar, without the point's number: saved on the pillar, then "which point?"
  {
    console.log("\n== Charge points: a QR of the whole pillar ==");
    fake.reset();
    fake.station.pointStation = true;
    fake.station.charging = true;
    const { context, page, errors } = await open("light");
    await page.waitForSelector("#arrival-scan", { timeout: 10000 });
    await page.click("#arrival-scan");
    await page.waitForSelector(".sheet.in #qr-video");
    await page.evaluate((t) => { window.__qrText = t; }, PILLAR_LINK);
    ok(await savedHas(page, "· CS0002"), "\"✓ QR salvato – … · CS0002\" (the pillar)");
    ok(lastSave()?.url === PILLAR_LINK, "saved on the pillar");
    await page.waitForSelector("#arrival-which", { timeout: 15000 });
    const asked = flat(await page.locator("#arrival").innerText());
    ok(asked.includes("quale punto?") && asked.includes("CS0002 · 01 CCS") && asked.includes("CS0002 · 02 Type 2") && !asked.includes("CS0001"), `charging with the pillar's QR: which point, of that pillar (${asked})`);
    await quiet(page);
    await page.screenshot({ path: path.join(OUT, "light-144-which-point.png") });
    await page.click('#arrival [data-pick$="2*02"]');
    ok(await toastHas(page, "Punto salvato: CS0002 · 02 · Type 2"), "\"Punto salvato: CS0002 · 02 · Type 2\"");
    ok(used().at(-1) === `${POINT_PILLAR}2*02`, "Home Assistant keeps it for the charge");
    await page.waitForFunction(() => !document.querySelector("#arrival-which"), null, { timeout: 15000 }).catch(() => {});
    ok(await page.locator("#arrival-which").count() === 0, "asked once");
    // on the map, both points of that pillar start with its QR
    await page.click('#tabs [data-tab="map"]');
    await page.locator(".mapside[data-state]").waitFor({ timeout: 15000 });
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(400);
    await page.click('#mapview [data-place="mb7"]');
    await page.waitForSelector(".sheet.in .points");
    const pays = await page.$$eval(".sheet.in .prow", (els) => els.map((e) => [e.querySelector(".pcode").textContent.trim(), !!e.querySelector(".btn.pay")]));
    ok(JSON.stringify(pays) === JSON.stringify([["CS0002 · 01", true], ["CS0001 · 01", false], ["CS0001 · 02", false], ["CS0002 · 02", true]]), `the pillar's QR starts both its points (${JSON.stringify(pays)})`);
    const bad = errors.filter((e) => !/favicon|ERR_|tile|Failed to load resource/i.test(e));
    ok(bad.length === 0, `pillar QR: no console errors${bad.length ? " " + bad.join(" | ") : ""}`);
    await context.close();
  }
}

export async function pointPopupCheck({ browser, fake, ok, OUT }) {
  console.log("\n== Charge points: the bubble on a wide screen ==");
  fake.reset();
  fake.station.pointStation = true;
  const context = await browser.newContext({ viewport: { width: 1280, height: 860 }, locale: "it-IT" });
  const page = await context.newPage();
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector(".hero, #install-go");
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector(".hero");
  await page.click('[data-tab="map"]');
  await page.waitForSelector('#mapview [data-place="mb7"]', { timeout: 15000 });
  await page.click('#mapview [data-place="mb7"]');
  await page.waitForSelector(".leaflet-popup .points.compact", { timeout: 10000 });
  const codes = await page.$$eval(".leaflet-popup .pcode", (els) => els.map((e) => e.textContent.trim()));
  ok(codes.join(" | ") === "CS0002 · 01 | CS0001 · 01 | CS0001 · 02 | CS0002 · 02", `the bubble shows the points in their groups (${codes.join(" | ")})`);
  await wait(400);
  await page.screenshot({ path: path.join(OUT, "light-145-bubble.png") });
  await context.close();
}

// alone: its own fake Home Assistant and browser
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await pointChecks({ browser, fake, ok, OUT }); await pointPopupCheck({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
