// 0.5.0rc5: what the QR's own page says of a point (plug, power, price, state since when), AC
// against DC, and "Start and pay" at a point that is free while the car seems plugged in at another
// one of the pillar. In the browser, against the fake Home Assistant. Run by run.mjs, or alone:
// node rc5_checks.mjs. The station, its codes, links, times and prices are made up.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";
import { NAMED_SITE, NAMED_STATION, plainId } from "./fake_car.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1";
const link = (pillar, n) => `https://laden.m8mit.de/start/${NAMED_SITE}CS000${pillar}*${n}`;
const at = (h, m) => { const d = new Date(); d.setHours(h, m, 0, 0); return d.toISOString(); };
const hhmm = (iso) => new Intl.DateTimeFormat("it-IT", { hour: "2-digit", minute: "2-digit" }).format(new Date(iso));

/** The QR codes of CS0002 · 1 (CCS) and CS0002 · 2 (Type 2), a receipt at CS0001 · 2. */
function seed(fake) {
  const qr = (id, n) => ({ id, station: NAMED_STATION.id, name: NAMED_STATION.name, operator: NAMED_STATION.operator, address: NAMED_STATION.address, lat: 51.6211, lon: 10.662,
    evse: `${NAMED_SITE}CS0002*${n}`, point: String(n), short: `CS0002 · ${n}`, url: link(2, n), domain: "laden.m8mit.de", warned: false, saved: "2026-12-01T09:00:00.000Z" });
  fake.addQr(qr("qm1", 1));
  fake.addQr(qr("qm2", 2));
  fake.addEntry({ id: "e18", kind: "charge", date: "2026-12-05", created: "2026-12-05T17:00:00.000Z", kwh: 18, total_cost: 8.82, location: "public", station: NAMED_STATION.name, source: "receipt",
    evse_id: `${NAMED_SITE}CS0001*2`, time_start: "16:20", time_end: "17:20", image: null, has_image: false });
}

/** What the page says (as points.live and points.compare give it): point 1 CCS 50 kW 0.49 € with a
 * car just plugged in, point 2 Type 2 22 kW 0.35 € free; the car seems to be at point 1. */
function live() {
  const checked = new Date().toISOString();
  const point = (n, plug, kw, dc, price, state, since, minutes) => [plainId(`${NAMED_SITE}CS0002*${n}`), {
    plug, kw, dc, plugs: [{ type: plug, kw, dc }], kw_car: Math.min(kw, dc ? 50 : 11), plug_sure: true, plug_by: "operator", price, price_by: "operator",
    status: state === "charging" ? "busy" : state, live: { state, since, checked }, minutes,
  }];
  return {
    points: Object.fromEntries([point(1, "CCS", 50, true, 0.49, "busy", at(13, 5), 25), point(2, "Type 2", 22, false, 0.35, "free", at(11, 40), 110)]),
    compare: { ac: { price: 0.35, kw_car: 11, minutes: 110 }, dc: { price: 0.49, kw_car: 50, minutes: 25 }, cheaper: "ac", save: 29, car_ac: 11 },
    suggest: { qm2: { evse: `${NAMED_SITE}CS0002*1`, short: "CS0002 · 1", plug: "CCS", dc: true, qr: "qm1", url: link(2, 1), domain: "laden.m8mit.de" } },
  };
}

async function open(browser, fake, scheme = "light") {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT", userAgent: IPHONE });
  await context.addInitScript(() => { try { Object.defineProperty(navigator, "standalone", { value: true }); } catch { /* already */ } });
  await context.route("https://laden.m8mit.de/**", (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<h1>Ladepark Erfunden</h1>" }));
  const page = await context.newPage();
  const errors = [], popups = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("popup", (p) => { popups.push(p.url()); p.close().catch(() => {}); });
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector(".hero, #install-go");
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector(".hero");
  const openStation = async () => {
    await page.click('#tabs [data-tab="map"]');
    await page.locator(".mapside[data-state]").waitFor({ timeout: 15000 });
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(400);
    await page.click(`#mapview [data-place="${NAMED_STATION.id}"]`);
    await page.waitForSelector(".sheet.in .points");
  };
  return { context, page, errors, popups, openStation };
}

export async function rc5Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const rowOf = (page, code) => page.locator(`.sheet.in .prow:has(.pcode:text-is("${code}"))`);
  const lastCall = (service) => fake.calls.filter((c) => c.service === service).at(-1)?.data;

  for (const scheme of ["light", "dark"]) {
    console.log(`\n== the point from the QR's own page (0.5.0rc5), ${scheme} ==`);
    fake.reset();
    fake.station.namedStation = true;
    fake.station.plugRules = true;
    fake.station.liveNext = live();
    seed(fake);
    const s = await open(browser, fake, scheme);
    const S = (n) => `${scheme}-43${n}`;
    await s.openStation();
    // the sheet asks Home Assistant, which asks the page: the points again, in place
    await s.page.waitForSelector(".sheet.in #pt-compare", { timeout: 10000 });
    const asked = fake.calls.filter((c) => c.action === "point_live");
    ok(asked.length >= 1 && asked[0].qr.sort().join() === "qm1,qm2", `opening the sheet asks about the QR codes of the platform (${JSON.stringify(asked.map((c) => c.qr))})`);
    const compare = flat(await s.page.locator(".sheet.in #pt-compare").innerText());
    ok(compare.startsWith("AC 0,35 €/kWh · DC 0,49 €/kWh – in AC risparmi 29 % (per la tua auto max 11 kW)"), `AC against DC: ${compare}`);
    ok(compare.includes("Fino all'80 %: ≈ 1 h 50 min in AC · ≈ 25 min in DC"), "the time to 80 % with each");
    const dc = flat(await rowOf(s.page, "CS0002 · 1").innerText()), ac = flat(await rowOf(s.page, "CS0002 · 2").innerText());
    ok(dc.includes("CCS · 50 kW") && dc.includes(`🔴 occupato dalle ${hhmm(at(13, 5))}`) && dc.includes("0,49 €/kWh"), `CS0002 · 1: CCS 50 kW, occupied since 13:05, 0.49 € (${dc.slice(0, 110)})`);
    ok(ac.includes("Type 2 · 22 kW") && ac.includes(`🟢 libero dalle ${hhmm(at(11, 40))}`) && ac.includes("0,35 €/kWh"), `CS0002 · 2: Type 2 22 kW, free since 11:40, 0.35 € (${ac.slice(0, 110)})`);
    ok(await rowOf(s.page, "CS0002 · 1").evaluate((e) => e.closest(".pgroup").dataset.group) === "dc"
      && await rowOf(s.page, "CS0002 · 2").evaluate((e) => e.closest(".pgroup").dataset.group) === "ac", "the plug from the page: each in its group, not «da confermare»");
    ok(flat(await s.page.locator(".sheet.in #pt-live").innerText()).startsWith("🔄 Stato dalla pagina del QR alle"), "when the page was asked");
    await shot(s.page, S("1-sheet"));

    // "Start and pay" at CS0002 · 2 (free): the car seems to be at CS0002 · 1
    await rowOf(s.page, "CS0002 · 2").locator("a.btn.pay").click();
    await s.page.waitForSelector("#pt-there.in", { timeout: 5000 });
    ok(!s.popups.length, "nothing opened before asking");
    const text = flat(await s.page.locator("#pt-there-text").innerText());
    ok(text === "La tua auto sembra collegata al punto CS0002 · 1 (CCS). Aprire quello?", `asked: ${text}`);
    const buttons = [flat(await s.page.locator("#pt-there-yes").innerText()), flat(await s.page.locator("#pt-there-no").innerText())];
    ok(buttons[0] === "⚡ Apri CS0002 · 1" && buttons[1] === "Apri comunque CS0002 · 2", `the two pages (${buttons.join(" | ")})`);
    await shot(s.page, S("2-car-there"));
    await s.page.click("#pt-there-yes");
    await wait(600);
    ok(s.popups.at(-1) === link(2, 1), `«Apri CS0002 · 1» opens that point's own QR (${s.popups.at(-1)})`);
    ok((lastCall("set_charge_point") || {}).evse?.endsWith("CS0002*1"), "and CS0002 · 1 is kept for the charge");

    // known only afterwards (Home Assistant's check after "Start and pay"): said at once
    if (scheme === "light") {
      // the station's sheet is still open under it
      ok(await s.page.locator(".sheet.in #pt-compare").count() === 1, "the station's sheet stays open");
      await rowOf(s.page, "CS0002 · 2").locator("a.btn.pay").click();
      await s.page.waitForSelector("#pt-there.in", { timeout: 5000 });
      await s.page.click("#pt-there-no");
      await wait(600);
      ok(s.popups.at(-1) === link(2, 2), "«Apri comunque CS0002 · 2»: this one");
      ok(!(await s.page.locator("#pt-there.in").count()), "…and not asked again by the check that follows");
    }
    ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
    await s.context.close();
  }

  // ---------------------------------------------------------------- the setting
  console.log("\n== the setting (0.5.0rc5) ==");
  fake.reset();
  fake.station.namedStation = true;
  seed(fake);
  const s = await open(browser, fake);
  await s.page.click('[data-tab="settings"]:visible');
  await s.page.waitForSelector("#qr-operator");
  ok(flat(await s.page.locator('label[for="qr-operator"]').innerText()) === "Dati del punto dalla pagina del QR" && await s.page.isChecked("#qr-operator"), "«Dati del punto dalla pagina del QR», on");
  const note = flat(await s.page.locator("#qr-operator").locator("xpath=ancestor::div[contains(@class,'row')]/following-sibling::div[1]").innerText());
  ok(note.includes("al massimo ogni 5 minuti") && note.includes("solo l'ID del punto"), `what it does, said (${note.slice(0, 80)}…)`);
  await s.page.locator("#qr-operator").evaluate((e) => { e.checked = false; e.dispatchEvent(new Event("change", { bubbles: true })); });
  await wait(500);
  ok(lastCall("set_charge_qr_options")?.operator_data === false, "turned off: saved in Home Assistant");
  const before = fake.calls.filter((c) => c.action === "point_live").length;
  await s.openStation();
  await wait(800);
  ok(fake.calls.filter((c) => c.action === "point_live").length === before, "turned off: the page is not asked");
  ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
  await s.context.close();
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await rc5Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
