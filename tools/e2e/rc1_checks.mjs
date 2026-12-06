// 0.5.0rc1: the QR codes saved at a station whose source does not know its points' codes, and the
// screen after a scan. In the browser, against the fake Home Assistant. Run by run.mjs, or alone:
// node rc1_checks.mjs. The station, its codes, the links and the receipt are made up.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";
import { NAMED_SITE, NAMED_STATION } from "./fake_car.mjs";
import { fakeCamera } from "./qr_checks.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();
const link = (pillar, n) => `https://laden.m8mit.de/start/${NAMED_SITE}CS000${pillar}*${n}`;
const dayAgo = (n) => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);
const ddmm = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;

/** The three QR codes saved there (the first by an older version, without its code) and my receipt. */
function seed(fake) {
  const qr = (id, pillar, n, short) => ({ id, station: NAMED_STATION.id, name: NAMED_STATION.name, operator: NAMED_STATION.operator, address: NAMED_STATION.address, lat: 51.6211, lon: 10.662,
    evse: `${NAMED_SITE}CS000${pillar}*${n}`, point: String(n), ...(short ? { short } : {}), url: link(pillar, n), domain: "laden.m8mit.de", warned: false, saved: `${dayAgo(1)}T09:00:00.000Z` });
  fake.addQr(qr("qn1", 1, 2, null));
  fake.addQr(qr("qn2", 2, 1, "CS0002 · 1"));
  fake.addQr(qr("qn3", 2, 2, "CS0002 · 2"));
  fake.addEntry({ id: "rc1r1", kind: "charge", date: dayAgo(2), created: `${dayAgo(2)}T17:00:00.000Z`, kwh: 20, total_cost: 9.8, location: "public", station: NAMED_STATION.name, source: "receipt", priced: true, evse_id: `${NAMED_SITE}CS0002*1`, image: null, has_image: false, latitude: 51.6211, longitude: 10.662 });
}

export async function rc1Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const rows = (page) => page.$$eval(".sheet.in .prow", (els) => els.map((e) => ({ code: e.querySelector(".pcode").textContent.trim(), text: e.textContent.replace(/\s+/g, " ").trim(), pay: !!e.querySelector("a.btn.pay"), scan: !!e.querySelector("[data-scan-point]"), lit: e.classList.contains("hl") })));

  for (const scheme of ["light", "dark"]) {
    console.log(`\n== QR codes on points without codes (0.5.0rc1), ${scheme} ==`);
    fake.reset();
    fake.station.namedStation = true;
    seed(fake);
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    await context.addInitScript(fakeCamera);
    await context.addInitScript(() => { window.__buzz = []; navigator.vibrate = (p) => { window.__buzz.push(p); return true; }; });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector(".hero");
    const S = (n) => `${scheme}-30${n}`;

    // 1. the station's sheet: four points with their codes, three with "QR ✓" and "Avvia e paga"
    await page.click('#tabs [data-tab="map"]');
    await page.locator(".mapside[data-state]").waitFor({ timeout: 15000 });
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(400);
    await page.click(`#mapview [data-place="${NAMED_STATION.id}"]`);
    await page.waitForSelector(".sheet.in .points");
    let list = await rows(page);
    ok(list.length === 4, `four points, not more (${list.length})`);
    ok(list.map((r) => r.code).join(" | ") === "CS0001 · 1 | CS0002 · 1 | CS0001 · 2 | CS0002 · 2", `every point with its code, none "Punto" (${list.map((r) => r.code).join(" | ")})`);
    const withQr = list.filter((r) => r.text.includes("QR ✓") && r.pay);
    ok(withQr.length === 3 && withQr.every((r) => r.text.includes("Avvia e paga") && !r.scan), `three points with "QR ✓" and "⚡ Avvia e paga", none of them "Scansiona QR" (${withQr.map((r) => r.code).join(", ")})`);
    const left = list.find((r) => r.code === "CS0001 · 1");
    ok(left && left.scan && !left.pay && left.text.includes("QR –"), `CS0001 · 1: "QR –" and "📷 Scansiona QR" (${left?.text})`);
    ok(left?.text.includes("dedotto"), "CS0001 · 1: its code worked out from the others is said");
    const count = flat(await page.locator(".sheet.in #pt-qr-count").textContent().catch(() => ""));
    ok(count.includes("3 di 4 punti con QR"), `on top: "3 di 4 punti con QR" (${count})`);
    const sheet = flat(await page.locator(".sheet.in").innerText());
    ok(sheet.includes(`Ultima volta: CS0002 · 1 il ${ddmm(dayAgo(2))}, 0,49 €/kWh`), "my price there: CS0002 · 1, the day, 0,49 €/kWh");
    ok(/0,49/.test(sheet) && /0,75/.test(sheet), "both my 0,49 and the public 0,75 are on the sheet");
    ok(list.find((r) => r.code === "CS0002 · 1")?.text.includes("💶 0,49"), "what I paid, on its point");
    await shot(page, S("1-points"));

    // 2. scanning the last one: the screen that stays, with the station, the code and the plug
    const scan = page.locator('.sheet.in .prow:has(.pcode:text-is("CS0001 · 1")) [data-scan-point]');
    await page.evaluate((t) => { window.__qrText = t; window.__buzz = []; }, link(1, 1));
    await scan.click();
    const shown = await page.waitForSelector("#qr-saved.in", { timeout: 15000 }).then(() => true, () => false);
    ok(shown, "after the scan a screen opens, not a message that goes");
    await wait(1200);   // the station asked again: the plug is filled in
    const done = flat(await page.locator("#qr-saved").innerText().catch(() => ""));
    ok(done.includes("✓") && done.includes("QR salvato") && done.includes("Erfunden Handel KG · CS0001 · 1 · CCS 50 kW"), `"✓ QR salvato – Erfunden Handel KG · CS0001 · 1 · CCS 50 kW" (${done})`);
    ok(await page.locator("#qr-saved a.btn.pay").innerText().then((x) => x.includes("Avvia e paga ora")) && await page.locator("#qr-done-ok").count() === 1, "\"⚡ Avvia e paga ora\" and \"OK\"");
    const buzzed = await page.evaluate(() => window.__buzz);
    ok(buzzed.some((p) => Array.isArray(p) && p.length >= 3), `the phone vibrates (${JSON.stringify(buzzed)})`);
    await wait(2500);
    ok(await page.locator("#qr-saved.in").count() === 1, "it stays until OK");
    await shot(page, S("2-saved"));

    // 3. OK: the station's sheet, that point lit up, with its QR
    await page.click("#qr-done-ok");
    await page.waitForSelector(".sheet.in .prow.hl", { timeout: 15000 }).catch(() => {});
    await wait(700);
    list = await rows(page);
    const lit = list.filter((r) => r.lit);
    ok(lit.length === 1 && lit[0].code === "CS0001 · 1" && lit[0].text.includes("QR ✓") && lit[0].pay, `then the station's sheet, CS0001 · 1 lit up with "QR ✓" (${lit.map((r) => r.text).join(" / ")})`);
    ok(flat(await page.locator(".sheet.in #pt-qr-count").textContent()).includes("4 di 4 punti con QR"), "\"4 di 4 punti con QR\"");
    ok(list.every((r) => !r.scan), "no point with a QR offers \"Scansiona QR\"");
    await shot(page, S("3-lit"));
    await page.locator(".sheet.in [data-close]").first().click();
    await wait(500);

    // 4. the same QR again: "already saved", with its code and the day
    await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
    await page.waitForSelector("#qrbox");
    const box = flat(await page.locator("#qrbox").innerText());
    ok(box.includes("Erfunden Handel KG · CS0001 · 2") && !/punto 2/i.test(box), "settings: the QR saved before has its code too (\"CS0001 · 2\", not \"punto 2\")");
    const saves = fake.calls.filter((c) => c.service === "save_charge_qr").length;
    await page.evaluate((t) => { window.__qrText = t; }, link(2, 1));
    await page.click('#qrbox [data-qr-again="qn2"]');
    await page.waitForSelector("#qr-saved.in", { timeout: 15000 }).catch(() => {});
    const again = flat(await page.locator("#qr-saved").innerText().catch(() => ""));
    ok(again.includes("QR già salvato") && again.includes(`Questo QR era già salvato (CS0002 · 1, dal ${ddmm(dayAgo(1))})`), `"Questo QR era già salvato (CS0002 · 1, dal …)" (${again})`);
    ok(fake.calls.filter((c) => c.service === "save_charge_qr").length === saves + 1 && fake.calls.filter((c) => c.service === "save_charge_qr").length > 0, "asked once, nothing new kept");
    await shot(page, S("4-again"));
    ok(errors.length === 0, "no page errors " + errors.join(" | "));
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
  try { await rc1Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
