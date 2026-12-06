// 0.5.0rc4: "⚡ Start and pay" in the browser chosen on this phone (iPhone, Android, default), the
// normal link when that browser is not there, the maps app chosen; and the plug of a point only
// from what is certain: asked after a scan, "Change plug type", a 18 kW charge at a point marked
// AC. In the browser, against the fake Home Assistant. Run by run.mjs, or alone: node rc4_checks.mjs.
// The station, its codes, links and amounts are made up.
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
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1";
const ANDROID = "Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36";
const link = (pillar, n, p = "start") => `https://laden.m8mit.de/${p}/${NAMED_SITE}CS000${pillar}*${n}`;
const rest = (pillar, n) => link(pillar, n).replace("https://", "");

/** The station: the QR of CS0002 · 1, and a receipt at CS0001 · 2 (so all four points have a code). */
function seed(fake) {
  fake.addQr({ id: "qm1", station: NAMED_STATION.id, name: NAMED_STATION.name, operator: NAMED_STATION.operator, address: NAMED_STATION.address, lat: 51.6211, lon: 10.662,
    evse: `${NAMED_SITE}CS0002*1`, point: "1", short: "CS0002 · 1", url: link(2, 1), domain: "laden.m8mit.de", warned: false, saved: "2026-12-01T09:00:00.000Z" });
  fake.addEntry({ id: "e18", kind: "charge", date: "2026-12-05", created: "2026-12-05T17:00:00.000Z", kwh: 18, total_cost: 8.82, location: "public", station: NAMED_STATION.name, source: "receipt",
    evse_id: `${NAMED_SITE}CS0001*2`, time_start: "16:20", time_end: "17:20", image: null, has_image: false });
}

async function open(browser, fake, { ua, scheme = "light" }) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT", userAgent: ua });
  await context.addInitScript(fakeCamera);
  // the web app installed on the Home Screen, as on the real iPhone
  await context.addInitScript(() => { try { Object.defineProperty(navigator, "standalone", { value: true }); } catch { /* already */ } });
  await context.route("https://laden.m8mit.de/**", (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<h1>Ladepark Erfunden</h1>" }));
  const page = await context.newPage();
  const errors = [], launched = [], popups = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("console", (m) => { const x = m.text().match(/Failed to launch '([^']+)'/); if (x) launched.push(x[1]); });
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
  const choose = async (id, value) => {
    await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
    await page.waitForSelector(`#${id}`);
    await page.selectOption(`#${id}`, value);
    await wait(200);
  };
  return { context, page, errors, launched, popups, openStation, choose };
}

export async function rc4Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const rowOf = (page, code) => page.locator(`.sheet.in .prow:has(.pcode:text-is("${code}"))`);
  const groupOf = (page, code) => rowOf(page, code).evaluate((e) => e.closest(".pgroup")?.dataset.group);
  const lastCall = (service) => fake.calls.filter((c) => c.service === service).at(-1)?.data;

  // ---------------------------------------------------------------- 1. the links, as built
  console.log("\n== Start and pay in the browser chosen (0.5.0rc4) ==");
  fake.reset();
  fake.station.namedStation = true;
  seed(fake);
  let s = await open(browser, fake, { ua: IPHONE });
  const built = await s.page.evaluate(async (url) => {
    const m = await import("/car_costs_static/app/open.js");
    const b = (browser, where) => m.browserUrl(url, browser, where);
    return {
      ios: ["default", "chrome", "firefox", "edge", "safari"].map((x) => b(x, "ios")),
      android: ["default", "chrome", "firefox", "edge", "safari"].map((x) => b(x, "android")),
      other: b("chrome", "other"), http: m.browserUrl("http://example.org/x", "chrome", "ios"),
      where: [m.platform(), m.platform("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", 5), m.platform("x Android 15", 0), m.platform("Mozilla/5.0 (Windows NT 10.0)", 0)],
      maps: ["apple", "google", "waze"].map((app) => m.mapsUrl(51.62, 10.66, { app, where: "ios" })),
      mapsDefault: [m.mapsUrl(51.62, 10.66, { app: "default", where: "ios" }), m.mapsUrl(51.62, 10.66, { app: "default", where: "android" })],
    };
  }, link(2, 1));
  ok(built.ios[0] === link(2, 1), "iPhone, default browser: the link itself");
  ok(built.ios[1] === `googlechromes://${rest(2, 1)}`, `iPhone, Chrome: googlechromes:// + the link without https:// (${built.ios[1]})`);
  ok(built.ios[2] === `firefox://open-url?url=${encodeURIComponent(link(2, 1))}`, "iPhone, Firefox: firefox://open-url?url=");
  ok(built.ios[3] === `microsoft-edge-https://${rest(2, 1)}`, "iPhone, Edge: microsoft-edge-https://");
  ok(built.ios[4] === `x-safari-https://${rest(2, 1)}`, "iPhone, Safari: x-safari-https://");
  ok(built.android[0] === link(2, 1), "Android, default: the link itself");
  ok(built.android[1] === `intent://${rest(2, 1)}#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url=${encodeURIComponent(link(2, 1))};end`, `Android, Chrome: an intent for com.android.chrome (${built.android[1]})`);
  ok(built.android[2].includes("package=org.mozilla.firefox") && built.android[3].includes("package=com.microsoft.emmx") && built.android[4] === link(2, 1), "Android: Firefox and Edge by intent, no Safari");
  ok(built.other === link(2, 1) && built.http === "http://example.org/x", "a computer: the link; never anything but https");
  ok(built.where.join() === "ios,ios,android,other", `iPhone, iPad, Android, computer (${built.where})`);
  ok(built.maps[0].startsWith("https://maps.apple.com/?daddr=51.62,10.66") && built.maps[1].startsWith("https://www.google.com/maps/dir/?api=1&destination=51.62,10.66") && built.maps[2] === "https://waze.com/ul?ll=51.62%2C10.66&navigate=yes", "Apple Maps, Google Maps, Waze");
  ok(built.mapsDefault[0].startsWith("https://maps.apple.com/") && built.mapsDefault[1].startsWith("https://www.google.com/maps/"), "default maps: Apple's on an iPhone, Google's on Android");

  // ---------------------------------------------------------------- 2. iPhone: Chrome chosen, not installed
  await s.choose("pay-browser", "chrome");
  const label = flat(await s.page.locator('label[for="pay-browser"]').innerText());
  ok(label === "Apri i pagamenti con", `Settings → QR → «${label}»`);
  const options = await s.page.$$eval("#pay-browser option", (els) => els.map((e) => e.textContent));
  ok(options.join("|") === "Browser predefinito|Chrome|Safari|Firefox|Edge", `the browsers (${options.join(" · ")})`);
  ok(await s.page.evaluate(() => localStorage.getItem("car_costs_pay_browser")) === "chrome", "kept on this phone");
  await shot(s.page, "light-420-settings");
  await s.openStation();
  const pay = rowOf(s.page, "CS0002 · 1").locator("a.btn.pay");
  ok(await pay.getAttribute("href") === link(2, 1), "the link on the button stays the one saved from the QR");
  await pay.click();
  await wait(600);
  ok(!s.popups.length && s.page.url().startsWith(fake.url), "Chrome is asked first: the app stays, no other page");
  await s.page.locator(".dialog.in").waitFor({ timeout: 5000 });
  const said = flat(await s.page.locator(".dialog.in").innerText());
  ok(said.startsWith("Chrome non si è aperto") && said.includes("Chrome non sembra installato su questo telefono"), `Chrome is not there: said (${said.slice(0, 90)})`);
  await shot(s.page, "light-421-missing");
  await s.page.click('.dialog.in [data-r="1"]');
  await wait(500);
  ok(s.popups.includes(link(2, 1)), `«Apri il link normale» opens the saved link (${s.popups.join(" ")})`);
  ok(s.launched.length === 0 || s.launched[0] === `googlechromes://${rest(2, 1)}`, `Chrome was asked first (${s.launched[0] || "no console line"})`);
  ok((lastCall("set_charge_point") || {}).evse?.includes("CS0002"), "the point is still kept for the charge");
  ok(JSON.parse(await s.page.evaluate(() => localStorage.getItem("car_costs_browser_missing"))).includes("chrome"), "this phone remembers Chrome is not there");
  await rowOf(s.page, "CS0002 · 1").locator("a.btn.pay").click();
  await wait(600);
  ok(!(await s.page.locator(".dialog.in").count()) && s.popups.filter((u) => u === link(2, 1)).length === 2, "said once: the second time the normal link at once");
  await wait(WAIT_MS);
  ok(!(await s.page.locator(".dialog.in").count()), "…and nothing said later");
  ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
  await s.context.close();

  // ---------------------------------------------------------------- 3. Android: Chrome by intent; default: the link
  fake.reset();
  fake.station.namedStation = true;
  seed(fake);
  s = await open(browser, fake, { ua: ANDROID });
  await s.choose("pay-browser", "chrome");
  await s.openStation();
  await rowOf(s.page, "CS0002 · 1").locator("a.btn.pay").click();
  await wait(WAIT_MS);
  ok(s.launched.length === 0 || s.launched[0].startsWith("intent://"), `Android: the intent first (${s.launched[0] || "no console line"})`);
  ok(await s.page.locator(".dialog.in").count() === 1, "then, not there: the normal link offered");
  await s.page.click('.dialog.in [data-r="0"]');
  await wait(300);
  await s.page.keyboard.press("Escape");
  await s.page.waitForSelector(".sheet.in", { state: "detached", timeout: 5000 }).catch(() => {});
  await s.choose("pay-browser", "default");
  ok(await s.page.evaluate(() => localStorage.getItem("car_costs_pay_browser")) === null, "default browser: nothing kept");
  // the maps app: Waze
  await s.choose("maps-app", "waze");
  await s.openStation();
  const nav = s.page.locator(".sheet.in #nav-chosen");
  ok(flat(await nav.innerText()) === "Apri in Waze" && (await nav.getAttribute("href")).startsWith("https://waze.com/ul?ll="), "Apri in Mappe: Waze, the one chosen");
  ok(!(await s.page.locator(".sheet.in #nav-apple, .sheet.in #nav-google").count()), "only the app chosen");
  const before = s.popups.length;
  await rowOf(s.page, "CS0002 · 1").locator("a.btn.pay").click();
  await wait(600);
  ok(s.popups.length === before + 1 && s.launched.filter((u) => u.startsWith("intent://")).length <= 1, "default browser: the link opens at once");
  ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
  await s.context.close();

  // ---------------------------------------------------------------- 4. the plug, asked after a scan
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== the plug of a point (0.5.0rc4), ${scheme} ==`);
    fake.reset();
    fake.station.namedStation = true;
    fake.station.plugRules = true;
    seed(fake);
    s = await open(browser, fake, { ua: IPHONE, scheme });
    const S = (n) => `${scheme}-42${n}`;
    await s.openStation();
    const groups = await s.page.$$eval(".sheet.in .pgroup", (els) => els.map((g) => [g.dataset.group, g.querySelectorAll(".prow").length]));
    ok(JSON.stringify(groups) === '[["unsure",4]]', `points named only in order: «Tipo presa da confermare» (${JSON.stringify(groups)})`);
    ok(flat(await s.page.locator('.sheet.in .pgroup[data-group="unsure"] .lbl').innerText()).toLowerCase().includes("tipo presa da confermare"), "the group says it");
    ok(flat(await rowOf(s.page, "CS0002 · 2").locator(".pinfo .t").innerText()).startsWith("tipo presa da confermare"), "no CCS from the number");
    await shot(s.page, S("1-unsure"));
    // scan the QR of CS0002 · 2: asked once, the likely one chosen
    await s.page.evaluate((t) => { window.__qrText = t; }, link(2, 2));
    await rowOf(s.page, "CS0002 · 2").locator("[data-scan-point]").click();
    await s.page.waitForSelector("#qr-saved.in", { timeout: 15000 });
    await s.page.waitForSelector("#qr-plug", { timeout: 10000 });
    ok(flat(await s.page.locator("#qr-plug b").innerText()) === "Questo punto è:", "«Questo punto è:»");
    const picks = await s.page.$$eval("#qr-plug [data-plug]", (els) => els.map((e) => [e.textContent.trim(), e.classList.contains("on")]));
    ok(picks.map((p) => p[0]).join(" · ") === "⚡ CCS (DC) · 🔌 Type 2 (AC)" && picks.filter((p) => p[1]).length === 1, `⚡ CCS (DC) · 🔌 Type 2 (AC), one chosen already (${JSON.stringify(picks)})`);
    await shot(s.page, S("2-ask"));
    await s.page.click('#qr-plug [data-plug="Type 2"]');
    await s.page.click("#qr-done-ok");
    await s.page.waitForSelector(".sheet.in .points");
    await wait(400);
    const said = lastCall("set_point_plug");
    ok(said?.plug === "Type 2" && said.evse.endsWith("CS0002*2"), `the answer is saved on the point (${JSON.stringify(said && { evse: said.evse, plug: said.plug })})`);
    ok(await groupOf(s.page, "CS0002 · 2") === "ac", "CS0002 · 2 is in the AC group");
    // "⋯" on every point: "Cambia tipo presa"
    const mores = await s.page.$$eval(".sheet.in .prow", (els) => els.map((e) => !!e.querySelector("[data-qr-more]")));
    ok(mores.length === 4 && mores.every(Boolean), "«⋯» on every point");
    await rowOf(s.page, "CS0002 · 1").locator("[data-qr-more]").click();
    const menu = flat(await rowOf(s.page, "CS0002 · 1").locator(".pmenu").innerText());
    ok(menu.includes("Cambia tipo presa") && menu.includes("Scansiona di nuovo") && menu.includes("Rimuovi QR"), `the menu (${menu})`);
    await rowOf(s.page, "CS0002 · 1").locator("[data-plug-change]").click();
    const kinds = flat(await rowOf(s.page, "CS0002 · 1").locator(".pmenu").innerText());
    ok(kinds.includes("CCS (DC)") && kinds.includes("Type 2 (AC)") && kinds.includes("CHAdeMO (DC)"), `CCS / Type 2 / CHAdeMO (${kinds})`);
    await shot(s.page, S("3-change"));
    await rowOf(s.page, "CS0002 · 1").locator('[data-plug-to="CCS"]').click();
    await s.page.waitForFunction(() => document.querySelector('.sheet.in .pgroup[data-group="dc"]'), null, { timeout: 10000 }).catch(() => {});
    ok(lastCall("set_point_plug")?.plug === "CCS" && await groupOf(s.page, "CS0002 · 1") === "dc", "«Cambia tipo presa» → CCS: in the DC group");
    // a charge at 18 kW at a point marked AC: asked
    fake.station.plugCheck = { evse: `${NAMED_SITE}CS0001*2`, kw: 18, date: "2026-12-05", entry: "e18" };
    await rowOf(s.page, "CS0001 · 2").locator("[data-qr-more]").click();
    await rowOf(s.page, "CS0001 · 2").locator("[data-plug-change]").click();
    await rowOf(s.page, "CS0001 · 2").locator('[data-plug-to="Type 2"]').click();
    await s.page.waitForSelector(".sheet.in .pcheck", { timeout: 10000 });
    const ask = flat(await s.page.locator(".sheet.in .pcheck span").innerText());
    ok(ask === "Hai caricato a 18 kW su un punto segnato AC: è un CCS?", `asked: ${ask}`);
    await shot(s.page, S("4-check"));
    await s.page.click(".sheet.in .pcheck [data-check-yes]");
    await s.page.waitForFunction(() => !document.querySelector(".sheet.in .pcheck"), null, { timeout: 10000 }).catch(() => {});
    const fixed = lastCall("set_point_plug");
    ok(fixed?.plug === "CCS" && fixed.seen === "e18" && await groupOf(s.page, "CS0001 · 2") === "dc", "«Sì, è CCS»: corrected, in the DC group, not asked again");
    ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
    await s.context.close();
  }
}
const WAIT_MS = 2200;   // the browser's 1.5 s, and a little more

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await rc4Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
