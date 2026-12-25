// Screenshots (390x844, light and dark) and checks of the web app against the fake Home Assistant.
// Usage: npm install && npx playwright install chromium && node run.mjs
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { execSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE, DEVICE_TOKEN, FRONTEND_DIR } from "./fake_ha.mjs";
import { qrChecks } from "./qr_checks.mjs";
import { pointChecks, pointPopupCheck } from "./point_checks.mjs";
import { qrPhotoChecks } from "./qr_photo_checks.mjs";
import { compareChecks } from "./compare_checks.mjs";
import { rc1Checks } from "./rc1_checks.mjs";
import { rc2Checks, rc2QrChecks } from "./rc2_checks.mjs";
import { rc3Checks } from "./rc3_checks.mjs";
import { kmB2Checks } from "./km_b2_checks.mjs";
import { alertsB2Checks } from "./alerts_b2_checks.mjs";
import { settingsB4Checks } from "./settings_b4_checks.mjs";
import { mapB5Checks } from "./map_b5_checks.mjs";
import { prices052Checks } from "./prices_052_checks.mjs";
import { sources053Checks } from "./sources_053_checks.mjs";
import { review054Checks } from "./review_054_checks.mjs";
import { homePlacesChecks } from "./home_places_checks.mjs";
import { chargeIconChecks } from "./charge_icon_checks.mjs";
import { keys051Checks, carLink051Checks } from "./keys_051_checks.mjs";
import { rc4Checks } from "./rc4_checks.mjs";
import { rc5Checks } from "./rc5_checks.mjs";
import { rc6Checks } from "./rc6_checks.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(here, "shots");
// 052: MIMIT's prices say the day of the extraction, yesterday's in the made-up data
const YESTERDAY_DM = (() => { const d = new Date(); d.setDate(d.getDate() - 1); return `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}`; })();
fs.mkdirSync(OUT, { recursive: true });

let failures = 0;
const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// The phone opens the link made in the panel: no Home Assistant login. On a desktop browser the app
// then offers to be installed; the tests continue in the browser.
async function openApp(page) {
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector(".hero, #install-go");
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector(".hero");
}

const fake = await startFake();
const browser = overviewFirst(await chromium.launch());

async function newPage(scheme, locale = "it-IT") {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale,
    permissions: [],
  });
  const page = await context.newPage();
  const errors = [];
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(`${m.type()}: ${m.text()}`); });
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  return { context, page, errors };
}

const shot = (page, name, opts = {}) => page.screenshot({ path: path.join(OUT, `${name}.png`), ...opts });
const settle = async (page, ms = 1300) => { await page.waitForLoadState("networkidle").catch(() => {}); await wait(ms); };

// a receipt photo for the upload: render something photo-like
async function receiptJpeg(browserCtx) {
  const p = await browserCtx.newPage();
  await p.setContent(`<body style="margin:0;width:900px;height:1400px;background:#f4f1ea;font:40px monospace"><div style="padding:80px">ARAL<br>Beispielhausen<br><br>Super E10<br>38,21 L x 1,767<br><br><b>GESAMT 67,50 EUR</b></div></body>`);
  const buf = await p.screenshot({ type: "jpeg", quality: 80, clip: { x: 0, y: 0, width: 900, height: 1400 } });
  await p.close();
  const file = path.join(OUT, "_receipt.jpg");
  fs.writeFileSync(file, buf);
  return file;
}

// the map: what is shown is chosen in the "Filters" sheet, and applied
async function filters(page, ...choices) {
  await page.click("#mapview .pills");
  await page.locator(".sheet.in.filtersheet").waitFor();
  for (const choice of choices) await page.click(`.filtersheet ${choice}`);
  await page.click("#f-apply");
  await page.waitForSelector(".sheet", { state: "detached" });
}
// on a phone the list is a sheet over the map: pulled all the way up, or closed again
async function pullList(page, state = "open") {
  await page.locator(".mapside[data-state]").waitFor();
  for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== state; i++) await page.click(".grip");
  await wait(400);
}

// ------------------------------------------------------------------ mockup
{
  const { context, page } = await newPage("dark");
  await page.goto(`file://${path.resolve(here, "../../mockup.html")}`);
  await shot(page, "mockup-dark", { fullPage: true });
  await context.close();
  const l = await newPage("light");
  await l.page.goto(`file://${path.resolve(here, "../../mockup.html")}`);
  await shot(l.page, "mockup-light", { fullPage: true });
  await l.context.close();
}

for (const scheme of ["light", "dark"]) {
  console.log(`\n== ${scheme} ==`);
  fake.reset();
  const { context, page, errors } = await newPage(scheme);
  const S = (n) => `${scheme}-${n}`;
  const receipt = await receiptJpeg(context);

  // no access yet: the app offers to ask for it (confirmed in Home Assistant), never Home Assistant's login
  await page.goto(`${fake.url}/car-costs`);
  await page.waitForSelector("#ask");
  await shot(page, S("00-request"));
  ok(await page.locator(".center h1").innerText() === "Richiedi l'accesso", "no token: \"Richiedi l'accesso\" in Italian, no link or QR asked");
  ok(await page.locator("#who").inputValue() === "Telefono", "the phone name is filled in");
  ok(!fake.calls.some((c) => c.action === "request"), "nothing is asked before the button is pressed");
  await page.click("#other");
  await page.waitForSelector("#paste");
  await shot(page, S("00-link"));
  ok(await page.locator(".center h1").innerText() === "Serve un collegamento", "no link: \"Serve un collegamento\" in Italian");
  ok((await page.locator(".center p").innerText()).includes("Copia il link dal pannello"), "no link: tells to copy the link from the panel");
  ok(!fake.calls.some((c) => c.action === "oauth"), "no redirect to Home Assistant's login");
  await page.fill("#pasted", "not a link");
  await page.click("#paste button");
  await page.waitForSelector(".center p");
  ok((await page.locator(".center p").innerText()).includes("non è valido"), "a wrong paste says the link is not valid");
  await page.fill("#pasted", `${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.click("#paste button");
  await page.waitForSelector("#install-go");
  await shot(page, S("00-install"));
  await page.click("#install-go");
  await page.waitForSelector(".hero");
  ok(!page.url().includes(LINK_CODE), "the link's code is out of the address once used");
  ok(await page.evaluate(([t]) => localStorage.getItem("car_costs_device") === t, [DEVICE_TOKEN]), "the phone keeps its own token");
  ok(fake.calls.filter((c) => c.action === "activate").length === 1 && !fake.calls.some((c) => c.action === "oauth"), "linked with one activation, no Home Assistant login");
  await settle(page);

  // overview
  await shot(page, S("01-overview"));
  await shot(page, S("01-overview-full"), { fullPage: true });
  const title = await page.locator("header.top h1").innerText();
  ok(title.startsWith("Kodiaq iV"), "overview shows the car name");
  ok((await page.locator(".big").innerText()).includes("1.052"), "savings shown in euro");
  ok((await page.locator(".pill").innerText()).includes("pareggio"), "break-even pill");
  ok(await page.locator(".grid .tile").count() === 4, "four tiles");
  ok(await page.locator(".list .row").count() === 3, "last 3 movements");
  const dash = await page.locator(".ring .fg").evaluate((c) => c.style.strokeDashoffset);
  ok(Number(dash) > 300 && Number(dash) < 352, "ring animated to 4%");

  // log
  await page.click('[data-tab="log"]');
  await settle(page, 500);
  await shot(page, S("02-log"));
  await shot(page, S("02-log-full"), { fullPage: true });
  ok(await page.locator(".monthhead").count() >= 3, "log grouped by month");
  await page.click('[data-filter="home"]');
  ok(await page.locator(".list .row").count() >= 2, "home filter keeps home charges and plug days");
  await shot(page, S("02-log-home"));
  await page.click('[data-filter="all"]');
  await page.fill("#search", "aral");
  ok(await page.locator(".list .row").count() === 2, "search by station");
  await page.fill("#search", "");

  // detail with receipt
  await page.locator('[data-open="e1"]').click();
  await page.waitForSelector(".receipt-thumb");
  await settle(page, 600);
  await shot(page, S("03-detail"));
  await page.click(".receipt-thumb");
  ok(await page.locator(".viewer img").count() === 1, "receipt opens full screen");
  await shot(page, S("03-detail-zoom"));
  await page.click(".viewer");

  // edit
  await page.click("#edit");
  await page.waitForSelector("#f_qty");
  await shot(page, S("04-edit"));
  await page.fill("#f_total", "68,10");
  await page.click("#save");
  await page.waitForSelector("#toast.in");
  const upd = fake.calls.findLast((c) => c.service === "update_entry");
  ok(upd && upd.data.total_cost === 68.1 && upd.data.entry_id === "e1" && upd.data.liters === 38.2, "edit sends update_entry with comma decimal parsed");
  await settle(page, 400);

  // delete (cancel first, then confirm)
  await page.locator('[data-open="e3"]').click();
  await page.waitForSelector("#del");
  await page.click("#del");
  await page.waitForSelector(".dialog.in");
  await shot(page, S("05-delete-confirm"));
  await page.click('.dialog [data-r="0"]');
  ok(!fake.calls.some((c) => c.service === "delete_entry"), "cancel does not delete");
  await page.click("#del");
  await page.waitForSelector(".dialog.in");
  await page.click('.dialog [data-r="1"]');
  await page.waitForSelector(".sheet", { state: "detached" });
  ok(fake.calls.some((c) => c.service === "delete_entry" && c.data.entry_id === "e3"), "delete sends delete_entry");

  // charts
  await page.click('#tabs [data-tab="overview"]'); await page.click('.seg [data-goto="charts"]');
  await settle(page, 600);
  await shot(page, S("06-charts"));
  await shot(page, S("06-charts-full"), { fullPage: true });
  ok(await page.locator(".chart svg").count() >= 4, "four charts");
  await page.locator(".chart [data-tip]").first().click();
  ok((await page.locator("[data-readout]").first().innerText()).includes("€"), "tapping a bar shows its value");
  await page.click('[data-range="3"]');
  await page.click('[data-range="0"]');

  // settings
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await settle(page, 300);
  await shot(page, S("07-settings"));
  ok((await page.locator("#fold-prices").innerText()).includes("0,320"), "electricity price read-only");
  ok((await page.locator('a[href$="/config/integrations/integration/car_costs"]').count()) === 0, "the phone has no link into Home Assistant");
  ok(await page.locator("#phones").count() === 0, "the phone has no link-a-phone section");

  // + sheet
  await page.click('[data-tab="overview"]');
  await page.click("#fab");
  await page.waitForSelector(".choice");
  await settle(page, 500);
  await shot(page, S("08-add-sheet"));

  // receipt scan (with AI)
  await page.setInputFiles("#scanfile", receipt);
  await page.waitForSelector(".scanbox");
  await wait(350);
  await shot(page, S("09-scanning"));
  await page.waitForSelector("#f_qty");
  await settle(page, 300);
  await shot(page, S("10-scan-form"));
  ok(await page.locator(".field.read").count() >= 2, "fields read by the AI are highlighted");
  ok((await page.inputValue("#f_qty")) === "38.21" && (await page.inputValue("#f_station")).startsWith("Aral"), "form pre-filled from the receipt");
  await page.click("#save");
  await page.waitForSelector("#toast.in");
  const added = fake.calls.findLast((c) => c.service === "add_refuel");
  ok(added && added.data.liters === 38.21 && added.data.image?.startsWith("media-source://"), "saving passes the photo's media id");
  await settle(page, 400);

  // scan with missing data
  fake.station.aiResult = { kind: "refuel", liters: 20.5, total_cost: null, date: new Date().toISOString().slice(0, 10), station: null, fuel: null, image: "media-source://media_source/local/car_costs/y.jpg", complete: false };
  await page.click("#fab");
  await page.waitForSelector("#scanfile");
  await page.setInputFiles("#scanfile", receipt);
  await page.waitForSelector("#f_qty");
  await settle(page, 300);
  await shot(page, S("11-scan-missing"));
  ok(await page.locator(".field.missing").count() === 1, "missing amount is marked red");
  await page.click("#save");
  ok(await page.locator(".field.bad").count() >= 1, "saving with a missing amount is refused");
  await wait(400);
  await shot(page, S("11-scan-missing-toast"));
  const tb = await page.locator("#toast").evaluate((e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return { top: r.top, bottom: r.bottom, bg: cs.backgroundColor, n: document.querySelectorAll("#toast").length }; });
  ok(tb.top >= 0 && tb.bottom < 90 && /^rgb\(/.test(tb.bg) && tb.n === 1, `toast is solid and sits at the top (top ${Math.round(tb.top)}, ${tb.bg})`);
  await page.keyboard.press("Escape");
  fake.station.aiResult = null;

  // scan without AI
  fake.station.ai = false;
  await settle(page, 400);
  await page.click("#fab");
  await page.waitForSelector("#scanfile");
  await page.setInputFiles("#scanfile", receipt);
  await page.waitForSelector("#manual");
  await shot(page, S("12-no-ai"));
  ok((await page.locator(".note").innerText()).includes("AI Task"), "clear message when AI is not set up");
  await page.click("#manual");
  await page.waitForSelector("#f_qty");
  await page.keyboard.press("Escape");
  fake.station.ai = true;

  // manual refuel
  await settle(page, 400);
  await page.click("#fab");
  await page.waitForSelector(".choice");
  await page.click('[data-kind="refuel"]');
  await page.waitForSelector("#f_qty");
  await settle(page, 300);
  await shot(page, S("13-form-refuel"));
  const inputs = await page.locator(".sheet input").evaluateAll((els) => els.map((e) => ({ id: e.id, size: parseFloat(getComputedStyle(e).fontSize) })));
  ok(inputs.every((i) => i.size >= 16), "all fields use at least 16px (no zoom on iPhone)");
  ok((await page.inputValue("#f_station")) !== "", "last station proposed");
  await page.fill("#f_qty", "31,5");
  await page.fill("#f_total", "55.10");
  await page.fill("#f_km", "12480");
  await page.click("#save");
  await page.waitForSelector("#toast.in");
  await wait(350);
  await shot(page, S("13-form-refuel-saved"));
  const r = fake.calls.findLast((c) => c.service === "add_refuel");
  ok(r.data.liters === 31.5 && r.data.total_cost === 55.1 && r.data.odometer === 12480, "comma and dot both accepted; km optional");
  await settle(page, 400);

  // home charge
  await page.click("#fab");
  await page.waitForSelector(".choice");
  await page.click('[data-kind="charge"]');
  await page.waitForSelector("#f_qty");
  await page.click('[data-seg="location"] [data-v="home"]');
  await shot(page, S("14-form-charge-home"));
  await page.fill("#f_qty", "21,4");
  await page.click("#save");
  await page.waitForSelector("#toast.in");
  const c = fake.calls.findLast((x) => x.service === "add_charge");
  ok(c.data.kwh === 21.4 && c.data.location === "home" && !("total_cost" in c.data), "home charge without cost leaves the cost to the integration");
  await settle(page, 400);

  // the 422 is the expected answer of the "AI not set up" case
  const real = errors.filter((e) => !/status of 422/.test(e));
  ok(real.length === 0, `no console errors${real.length ? ": " + real.join(" | ") : ""}`);
  await context.close();
}

// ------------------------------------------------- offline, languages, PWA
{
  console.log("\n== offline / languages / pwa ==");
  const { context, page, errors } = await newPage("dark");
  await openApp(page);
  await page.evaluate(() => navigator.serviceWorker.ready);
  await settle(page, 800);
  const cdp = await context.newCDPSession(page);
  const inst = await cdp.send("Page.getInstallabilityErrors");
  ok(inst.installabilityErrors.length === 0, `installable PWA${inst.installabilityErrors.length ? ": " + JSON.stringify(inst.installabilityErrors) : ""}`);
  const manifest = await page.evaluate(() => fetch(document.querySelector('link[rel="manifest"]').href).then((r) => r.json()));
  ok(manifest.icons.some((i) => i.sizes === "192x192") && manifest.icons.some((i) => i.sizes === "512x512"), "manifest has 192 and 512 icons");
  ok(await page.evaluate(() => !!document.querySelector('link[rel="apple-touch-icon"]')), "apple-touch-icon present");
  ok(await page.evaluate(() => getComputedStyle(document.body).paddingBottom !== undefined) && (await page.content()).includes("viewport-fit=cover"), "safe-area viewport");
  await context.setOffline(true);
  await page.reload();
  await page.waitForSelector(".hero", { timeout: 8000 });
  await settle(page, 600);
  await shot(page, "dark-15-offline");
  ok((await page.locator(".offline-badge").innerText()).toLowerCase() === "offline", "offline: cached summary with the offline badge");
  await context.setOffline(false);
  await context.close();
  ok(errors.filter((e) => !/Failed to load resource|net::ERR/.test(e)).length === 0, "no console errors offline/online" + errors.join(" | "));

  // the phone speaks Home Assistant's language, whatever the phone's own is
  for (const [ha, loc, expect] of [["de", "it-IT", "Kosten"], ["en", "de-DE", "Costs"], ["fr", "it-IT", "Costs"], ["cs", "it-IT", "Náklady"]]) {
    fake.reset(); fake.station.language = ha;
    const p = await newPage("light", loc);
    await p.page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await p.page.waitForSelector(".hero, #install-go");
    if (await p.page.locator("#install-go").count()) await p.page.click("#install-go");
    await p.page.waitForSelector(".hero");
    await settle(p.page);
    await shot(p.page, `light-16-ha-${ha}`);
    ok((await p.page.locator('[data-tab="overview"]').innerText()).includes(expect), `Home Assistant in "${ha}", phone in ${loc}: tab label "${expect}"`);
    await p.context.close();
  }
}

// ------------------------------- Home Assistant's language, "what is included", currency, public price
{
  console.log("\n== language of Home Assistant / currency / public price ==");
  fake.reset(); fake.station.language = "de";
  const { context, page, errors } = await newPage("light", "it-IT");
  await page.goto(`${fake.url}/car-costs`);
  await page.waitForSelector("#ask");
  await shot(page, "light-17-de-request");
  ok(await page.locator(".center h1").innerText() === "Zugriff anfragen", "German from the very first screen (the phone is Italian)");
  await openApp(page);
  await settle(page);
  const big = await page.locator(".big").innerText();
  ok(/1\.052\s€/.test(big), `German amounts (${big.replace(/\s+/g, " ")})`);
  const date = await page.evaluate(async () => (await import("/car_costs_static/app/i18n.js?v=0.5.0b6")).dateLabel("2026-12-01"));
  ok(date === "01.12.2026", `German date (${date})`);
  const inc = page.locator("#included");
  ok((await inc.locator("summary").innerText()).includes("Was ist enthalten") && !(await inc.evaluate((e) => e.open)), "overview: \"what is included\", closed");
  await inc.locator("summary").click();
  ok((await inc.innerText()).includes("VW Passat B8"), "the note names the old car");
  await shot(page, "light-17-de-included", { fullPage: true });
  await page.click('[data-tab="log"]'); await page.click('[data-tab="overview"]'); await wait(200);
  ok(await page.locator("#included").evaluate((e) => e.open), "the note stays open after coming back");

  // a choice made by hand wins on this device; "automatic" goes back to Home Assistant's
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  ok((await page.locator("#lang option:checked").innerText()) === "Automatisch (Sprache von Home Assistant)", "settings: the language is automatic by default");
  await page.selectOption("#lang", "it");
  await page.reload(); await page.waitForSelector("#tabs"); await settle(page, 500);
  ok((await page.locator('[data-tab="overview"]').innerText()).includes("Spese"), "chosen by hand: kept on this phone");
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.selectOption("#lang", "auto");
  ok((await page.locator('[data-tab="overview"]').innerText()).includes("Kosten"), "back to automatic: German again");
  // Home Assistant changes language: the phone follows at the next start
  fake.station.language = "en";
  await page.reload(); await page.waitForSelector("#tabs"); await settle(page, 800);
  ok((await page.locator('[data-tab="overview"]').innerText()).includes("Costs"), "Home Assistant switched to English: the phone follows");

  // currency and public charging price
  fake.station.currency = "CZK"; fake.station.awayPrice = 15;
  await page.reload(); await page.waitForSelector("#tabs"); await settle(page, 800);
  await page.click('[data-tab="overview"]'); await page.waitForSelector(".big");
  const czk = await page.locator(".big").innerText();
  ok(/CZK|Kč/.test(czk) && !czk.includes("€"), `amounts in the car's currency, not converted (${czk.replace(/\s+/g, " ")})`);
  await shot(page, "light-17-czk");
  await page.click("#fab"); await page.waitForSelector(".choice");
  await page.click('[data-kind="charge"]'); await page.waitForSelector("#f_qty");
  await page.click('[data-seg="location"] [data-v="public"]');
  const hint = await page.locator('[data-f="total"]').innerText();
  ok(hint.includes("Kč") && hint.includes("15.000"), `public charge: the amount is optional, the public price is used (${hint.replace(/\s+/g, " ")})`);
  await shot(page, "light-17-away-price");
  await page.fill("#f_qty", "10");
  await page.click("#save"); await page.waitForSelector("#toast.in");
  const away = fake.calls.findLast((x) => x.service === "add_charge");
  ok(away.data.location === "public" && !("total_cost" in away.data), "the integration gets the charge without an amount");
  await context.close();
  ok(errors.filter((e) => !/Failed to load resource/.test(e)).length === 0, `no console errors${errors.length ? " " + errors.join(" | ") : ""}`);
  fake.reset();
}

// "Esci" forgets the token on the phone; a revoked phone is sent back to the link screen
{
  const { context, page } = await newPage("light");
  await openApp(page);
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.click("#logout");
  await page.waitForSelector("#ask");
  ok(await page.evaluate(() => !localStorage.getItem("car_costs_device")), "the token is removed from the phone");
  await openApp(page);
  fake.station.revoked = true;                 // unlinked from the panel
  await page.reload();
  await page.waitForSelector("#ask");
  ok((await page.locator(".center p").innerText()).includes("scollegato"), "an unlinked phone is told to ask for access again");
  ok(await page.evaluate(() => !localStorage.getItem("car_costs_device")), "an unlinked phone forgets its token");
  fake.station.revoked = false;
  await context.close();
}

// the request: ask, wait with the code, the administrator confirms in Home Assistant
{
  fake.reset();
  const { context, page } = await newPage("light");
  await page.goto(`${fake.url}/car-costs`);
  await page.click("#ask button");
  await page.waitForSelector(".codebox");
  await wait(600);
  await shot(page, "light-00-waiting");
  ok((await page.locator(".codebox").innerText()) === "4821", "waiting: the check code is shown");
  ok((await page.locator(".center p").innerText()).includes("Conferma sul telefono di Home Assistant"), "waiting: \"Conferma sul telefono di Home Assistant\"");
  const asked = fake.calls.find((c) => c.action === "request");
  ok(asked && asked.name === "Telefono" && !asked.auth, "the request carries the phone name and no credentials");
  await page.reload();                                    // the app was closed and opened again
  await page.waitForSelector(".codebox");
  ok((await page.locator(".codebox").innerText()) === "4821" && fake.calls.filter((c) => c.action === "request").length === 1, "closed and reopened: it keeps waiting, no second request");
  await wait(1800);
  ok(fake.calls.some((c) => c.action === "poll"), "the phone checks the request");
  ok(await page.evaluate(() => !localStorage.getItem("car_costs_device")), "no token while waiting");
  fake.decide("approved");
  await page.waitForSelector("#install-go", { timeout: 9000 });
  ok(await page.evaluate(([x]) => localStorage.getItem("car_costs_device") === x && !localStorage.getItem("car_costs_request"), [DEVICE_TOKEN]), "approved: the phone keeps the token it was given");
  await page.click("#install-go");
  await page.waitForSelector(".hero");
  ok(true, "approved: the overview opens");
  await context.close();
}
{
  const { context, page } = await newPage("light");
  await page.goto(`${fake.url}/car-costs`);
  await page.click("#ask button");
  await page.waitForSelector(".codebox");
  fake.decide("rejected");
  await page.waitForSelector("#ask", { timeout: 9000 });
  ok((await page.locator(".center p").innerText()).includes("rifiutata"), "rejected: a clear message");
  ok((await page.locator("#ask button").innerText()) === "Riprova", "rejected: a Retry button");
  await page.click("#ask button");
  await page.waitForSelector(".codebox");
  await page.click("#cancel-req");
  await page.waitForSelector("#ask");
  ok(fake.calls.some((c) => c.action === "cancel") && await page.evaluate(() => !localStorage.getItem("car_costs_request")), "Cancel withdraws the request");
  await page.click("#ask button");
  await page.waitForSelector(".codebox");
  fake.decide("expired");
  await page.waitForSelector("#ask", { timeout: 9000 });
  ok((await page.locator(".center p").innerText()).includes("scaduta"), "expired: a clear message");
  fake.station.limited = true;
  await page.click("#ask button");
  await page.waitForFunction(() => document.querySelector(".center p")?.textContent.includes("Troppe richieste"));
  ok(true, "too many requests: told to wait");
  fake.station.limited = false;
  await context.close();
}

// updating: a phone that has 0.3.0b6 (cached by the browser) runs 0.5.0b6 when Home Assistant serves it
{
  fake.reset();
  const repo = path.resolve(here, "../..");
  const old = path.join(os.tmpdir(), `car_costs_b6_${process.pid}`);
  let haveOld = true;
  try {
    fs.rmSync(old, { recursive: true, force: true }); fs.mkdirSync(old, { recursive: true });
    execSync(`git archive v0.3.0b6 custom_components/car_costs/frontend | tar -x -C "${old}"`, { cwd: repo, stdio: "ignore", shell: true });
  } catch { haveOld = false; }
  if (!haveOld) console.log("  (tag v0.3.0b6 not found: update test skipped)");
  else {
    fake.station.root = path.join(old, "custom_components/car_costs/frontend");
    fake.station.version = "0.3.0b6";
    const { context, page } = await newPage("light");
    await page.goto(`${fake.url}/car-costs`);
    await page.waitForSelector("#ask");
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.reload(); await page.waitForSelector("#ask");
    ok(await page.evaluate(() => document.documentElement.dataset.version === undefined), "the phone runs 0.3.0b6 (installed, cached)");
    ok(await page.evaluate(() => !!navigator.serviceWorker.controller), "0.3.0b6 has its service worker");
    fake.station.root = FRONTEND_DIR;   // Home Assistant is updated to 0.5.0b6
    fake.station.version = "0.5.0b6";
    await page.reload();                 // the phone opens the app again, nothing is cleared by hand
    await page.waitForFunction(() => document.documentElement.dataset.version === "0.5.0b6", null, { timeout: 15000 });
    ok(true, "reopened: 0.5.0b6 runs");
    await page.waitForSelector("#ask");
    await page.waitForFunction(async () => (await caches.keys()).join() === "car-costs-0.5.0b6", null, { timeout: 8000 });
    ok(true, "the old cache is gone, the new one is named after the version");
    ok(await page.evaluate(() => [...document.scripts].every((s) => !s.src || s.src.includes("?v=0.5.0b6"))), "scripts are loaded by versioned addresses");
    await context.close();
    fs.rmSync(old, { recursive: true, force: true });
  }
  // a page that is out of date reloads once, never in a loop
  fake.reset();
  fake.station.version = "0.5.0b7";
  fake.station.files = "0.5.0b6";       // Home Assistant says newer, the files stay as they are
  const { context, page } = await newPage("light");
  let loads = 0;
  page.on("request", (r) => { if (r.isNavigationRequest() && r.url().includes("/app/index.html")) loads++; });
  await page.goto(`${fake.url}/car-costs`);
  await page.waitForSelector("#ask");
  await wait(6000);
  ok(loads === 2, `a newer version on the server: the page reloads once (opened ${loads} times)`);
  await context.close();
  fake.reset();
}

// the app follows the integration by itself: open, in the background, closed; a restart is no error
{
  console.log("\n== self update ==");
  fake.reset();
  const { context, page, errors } = await newPage("dark");
  await openApp(page);
  await page.evaluate(() => navigator.serviceWorker.ready);
  const running = (v, timeout) => page.waitForFunction((x) => document.documentElement.dataset.version === x, v, { timeout, polling: 200 });
  const version = () => page.evaluate(() => document.documentElement.dataset.version);
  const wake = () => page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  const sheetGone = (p) => p.waitForSelector(".sheet", { state: "detached" });
  ok(await version() === "0.5.0b6" && await page.locator(".news").count() === 0, "0.5.0b6 runs; a first installation is told nothing new");

  // (a) open in front: Home Assistant restarts with the next version
  fake.station.down = true;
  await page.waitForSelector("#ha-banner", { timeout: 30000 });
  ok((await page.locator("#ha-banner").innerText()).includes("si sta riavviando") && await page.locator(".hero").count() === 1 && await page.locator("#toast.in").count() === 0, "restarting: it says so, keeps what it shows, no error");
  await shot(page, "40-restarting");
  await wait(6000);
  fake.station.version = "0.5.0b7";
  fake.station.down = false;
  const back = Date.now();
  await running("0.5.0b7", 30000);
  ok(Date.now() - back < 30000, `(a) open in front: the new version runs by itself after ${Math.round((Date.now() - back) / 1000)} s`);
  await page.waitForSelector(".sheet.in .news", { timeout: 10000 });
  await wait(500);
  await shot(page, "41-updated");
  ok((await page.locator(".sheet h2").innerText()).includes("Aggiornata alla 0.5.0b7") && await page.locator(".news li").count() >= 2, "told once what is new");
  ok(await page.locator("#ha-banner").count() === 0, "the notice of the restart is gone");
  await page.click(".sheet [data-close].btn");
  await sheetGone(page);
  await page.reload(); await page.waitForSelector(".hero"); await wait(1500);
  ok(await page.locator(".news").count() === 0, "only once");
  await page.waitForFunction(async () => (await caches.keys()).join() === "car-costs-0.5.0b7", null, { timeout: 15000 });
  ok(true, "only the cache of the running version is left");

  // never while a form is being filled in
  await page.click("#fab");
  await page.click('.sheet [data-kind="refuel"]');
  await page.fill("#f_qty", "12,5");
  fake.station.version = "0.5.0b8";
  await wake(); await wait(3000);
  ok(await version() === "0.5.0b7" && await page.locator("#f_qty").inputValue() === "12,5", "a form is open: the update waits");
  await page.click(".sheet .x");
  await running("0.5.0b8", 15000);
  ok(true, "the form is closed: it updates");
  await page.waitForSelector(".sheet.in .news", { timeout: 10000 });
  await page.click(".sheet .x"); await sheetGone(page);

  // (b) in the background, then back to the front
  await page.evaluate(() => { Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange")); });
  fake.station.version = "0.5.0b9";
  await wait(1500);
  await page.evaluate(() => { delete document.hidden; document.dispatchEvent(new Event("visibilitychange")); });
  const front = Date.now();
  await running("0.5.0b9", 10000);
  ok(true, `(b) back to the front: updated at once (${Math.round((Date.now() - front) / 1000)} s)`);
  await page.waitForFunction(async () => (await caches.keys()).join() === "car-costs-0.5.0b9", null, { timeout: 15000 });

  // (c) closed, and opened again from the home screen
  await page.close();
  fake.station.version = "0.5.0b10";
  const again = await context.newPage();
  const seen = [];
  await again.addInitScript(() => new MutationObserver(() => { const v = document.documentElement?.dataset.version; if (v) (window.__seen ||= new Set()).add(v); }).observe(document, { attributes: true, subtree: true, childList: true }));
  again.on("request", (r) => { if (r.url().includes("app.js?v=")) seen.push(r.url().split("?v=")[1]); });
  await again.goto(`${fake.url}/car-costs`);
  await again.waitForFunction(() => document.documentElement.dataset.version === "0.5.0b10", null, { timeout: 15000 });
  ok(await again.evaluate(() => [...window.__seen].join()) === "0.5.0b10", "(c) closed and opened again: never the old version from the cache");

  // closed while Home Assistant is away: the kept app opens
  fake.station.down = true;
  await again.reload();
  await again.waitForSelector(".hero", { timeout: 15000 });
  await again.waitForSelector("#ha-banner", { timeout: 15000 });
  ok(true, "opened during a restart: the kept app and its data, with the notice");
  fake.station.down = false;
  await again.waitForSelector("#ha-banner", { state: "detached", timeout: 15000 });
  ok(true, "Home Assistant is back: the notice goes");
  ok(errors.filter((e) => e.startsWith("pageerror")).length === 0, `no page errors (${errors.filter((e) => e.startsWith("pageerror")).join()})`);
  await context.close();
  fake.reset();
}

// the panel in Home Assistant's sidebar follows too
{
  fake.reset();
  const context = await browser.newContext({ viewport: { width: 1200, height: 800 }, locale: "it-IT" });
  const page = await context.newPage();
  await page.goto(`${fake.url}/host`);
  const frame = page.frameLocator("iframe");
  await frame.locator(".hero").waitFor({ timeout: 10000 });
  ok((await page.evaluate(() => window.__panel.shadowRoot.querySelector("iframe").src)).includes("v=0.5.0b6"), "the panel opens the app with the version in its address");
  fake.station.version = "0.5.0b7";
  const inside = () => page.evaluate(() => window.__panel.shadowRoot.querySelector("iframe").contentDocument?.documentElement?.dataset.version);
  const t0 = Date.now();
  while (await inside() !== "0.5.0b7" && Date.now() - t0 < 30000) await wait(500);
  ok(await inside() === "0.5.0b7", "the panel's app updates itself");
  await context.close();
  fake.reset();
}

// permissions: "view only" has no + and no edit/delete
{
  const { context, page } = await newPage("light");
  fake.station.perm = "view";
  await openApp(page);
  ok(await page.locator("#fab").evaluate((e) => getComputedStyle(e).visibility) === "hidden", "view only: no + button");
  await page.locator('[data-tab="log"]').click();
  await page.locator('[data-open="e1"]').click();
  await page.waitForSelector(".sheet.in");
  ok(await page.locator("#edit").count() === 0 && await page.locator("#del").count() === 0, "view only: no edit or delete in the details");
  await page.keyboard.press("Escape");
  fake.station.perm = "add";
  await page.reload(); await page.waitForSelector(".hero");
  await page.locator('[data-tab="log"]').click();
  await page.locator('[data-open="e1"]').click();
  await page.waitForSelector(".sheet.in");
  ok(await page.locator("#edit").count() === 0, "add only: cannot edit");
  fake.station.perm = "edit";
  await context.close();
}

// an iPhone opening the link in Safari: the link waits in the address for the Home Screen icon
{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT",
    userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1" });
  const page = await context.newPage();
  fake.calls.length = 0;
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector(".center h1");
  ok(await page.locator(".center h1").innerText() === "Metti l'app sulla schermata Home", "iPhone in Safari: how to add the app to the Home Screen");
  ok(!fake.calls.some((c) => c.action === "activate"), "iPhone in Safari: the link is not used up in the browser");
  ok(!page.url().includes("c=") && !page.url().includes("?"), "iPhone in Safari: no link code is ever left in the address the icon is made from");
  await wait(900);
  await shot(page, "light-00-install-iphone");
  ok(await page.locator('link[rel="manifest"]').count() === 0, "iPhone: no manifest, so the icon opens the page address");
  // an old link code in the query (an icon made by an earlier version) is not passed on by /car-costs
  const hop = await fetch(`${fake.url}/car-costs?c=${LINK_CODE}&x=1`, { redirect: "manual" });
  ok(!hop.headers.get("location").includes("c=") && hop.headers.get("location").includes("x=1"), "/car-costs drops a link code and keeps other parameters");

  // The Home Screen icon keeps its first address for ever: .../index.html?c=<code already used>. The phone
  // has its token, so it goes straight in: no "link not valid", on every reopening.
  fake.reset();
  fake.station.strictLinks = true;
  await fetch(`${fake.url}/api/car_costs/app/activate`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: LINK_CODE }) });   // the link is used up
  const stale = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: "it-IT", userAgent: await page.evaluate(() => navigator.userAgent) });
  await stale.addInitScript(([k, v]) => { Object.defineProperty(navigator, "standalone", { value: true }); if (!localStorage.getItem(k)) localStorage.setItem(k, v); }, ["car_costs_device", DEVICE_TOKEN]);
  const icon = await stale.newPage();
  const activations = () => fake.calls.filter((c) => c.action === "activate").length;
  const before = activations();
  let allIn = true, noBad = true;
  for (let i = 1; i <= 6; i++) {
    await icon.goto(`${fake.url}/car_costs_static/app/index.html?c=${LINK_CODE}`);
    await icon.waitForSelector(".hero, #paste, .center h1", { timeout: 10000 });
    allIn = allIn && await icon.locator(".hero").count() === 1;
    noBad = noBad && !(await icon.locator("body").innerText()).includes("non è valido") && await icon.locator("#paste").count() === 0;
    if (i === 1) { await wait(300); await shot(icon, "light-00-icon-used-link"); }
  }
  ok(allIn && noBad, "the icon with an old address (?c=<used code>) and a token enters 6 times in a row, never \"link not valid\"");
  ok(!icon.url().includes("c="), "the old code leaves the address");
  ok(activations() === before, "a phone with a token does not even try the old link");
  await stale.close();
  // the page itself carries no manifest (Safari reads it while loading), whoever opens it
  const html = await fetch(`${fake.url}/car_costs_static/app/index.html`).then((r) => r.text());
  ok(!/rel=["']manifest["']/.test(html), "index.html has no static manifest link");
  // Safari, no link: the instructions, and no request (the icon makes it)
  fake.reset();
  const sctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: "it-IT", userAgent: await page.evaluate(() => navigator.userAgent) });
  const safari = await sctx.newPage();
  await safari.goto(`${fake.url}/car-costs`);
  await safari.waitForSelector(".center h1");
  ok(await safari.locator(".center h1").innerText() === "Metti l'app sulla schermata Home", "iPhone in Safari: instructions, not a request");
  ok((await safari.locator(".center p").innerText()).includes("conferma la richiesta"), "iPhone: tells to confirm the request after opening the icon");
  ok(!fake.calls.some((c) => c.action === "request") && await safari.locator("#other").count() === 1, "iPhone in Safari: no request, other ways offered");
  // the Home Screen icon: empty storage, no link in the address: it asks, the administrator confirms
  const home = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: "it-IT", userAgent: await safari.evaluate(() => navigator.userAgent) });
  await home.addInitScript(() => Object.defineProperty(navigator, "standalone", { value: true }));
  const icon2 = await home.newPage();
  await icon2.goto(`${fake.url}/car-costs`);
  await icon2.waitForSelector("#ask");
  ok(await icon2.locator("#who").inputValue() === "iPhone", "the icon: the name is \"iPhone\"");
  await icon2.click("#ask button");
  await icon2.waitForSelector(".codebox");
  await wait(900);
  await shot(icon2, "light-00-waiting-iphone");
  fake.decide("approved");
  await icon2.waitForSelector(".hero", { timeout: 9000 });
  ok(true, "the icon: request, confirmation, overview");
  await home.close();
  await sctx.close();
  await context.close();
}

// ------------------------------------------- the panel inside Home Assistant
{
  console.log("\n== panel (side menu) ==");
  for (const [name, w, h, narrow] of [["phone", 390, 844, true], ["tablet", 1280, 800, false]]) {
    for (const scheme of ["light", "dark"]) {
      fake.reset();
      const context = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, isMobile: narrow, hasTouch: narrow, colorScheme: scheme === "dark" ? "light" : "dark", locale: "it-IT" });
      await context.addInitScript(() => localStorage.setItem("car_costs_welcome", "1"));
      const page = await context.newPage();
      const errors = [];
      page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(m.text()); });
      page.on("pageerror", (e) => errors.push(e.message));
      await page.goto(`${fake.url}/host?dark=${scheme === "dark" ? 1 : 0}&narrow=${narrow ? 1 : 0}`);
      const frame = page.frameLocator("iframe");
      await frame.locator(".hero").waitFor({ timeout: 10000 });
      await wait(1500);
      const tag = `panel-${name}-${scheme}`;
      const ph = await page.locator("car-costs-panel").evaluate((e) => e.getBoundingClientRect().height);
      ok(Math.abs(ph - h) < 2, `${tag}: panel fills the screen height (${Math.round(ph)} of ${h})`);
      await shot(page, tag);
      ok(!fake.calls.some((c) => c.action === "oauth"), `${tag}: no login, no token request`);
      ok(await page.evaluate(() => window.__fetches > 0), `${tag}: calls go through hass.fetchWithAuth`);
      // the phone's colour scheme is the opposite of Home Assistant's: the panel must follow Home Assistant
      const theme = await frame.locator("html").evaluate((e) => e.dataset.theme);
      ok(theme === scheme, `${tag}: follows Home Assistant's theme (${theme})`);
      // Home Assistant sets `hass` at every state change in the house: with the same theme, the iframe
      // must not be touched at all (no attribute, no node, no text mutation => no flicker)
      const muts = await page.evaluate(async () => {
        const doc = window.__panel.shadowRoot.querySelector("iframe").contentDocument;
        let n = 0;
        const mo = new MutationObserver((l) => { n += l.length; });
        mo.observe(doc, { attributes: true, childList: true, subtree: true, characterData: true });
        const el = window.__panel;
        for (let i = 0; i < 50; i++) { el.hass = { ...el.hass }; await new Promise((r) => setTimeout(r, 5)); }
        await new Promise((r) => setTimeout(r, 300));
        n += mo.takeRecords().length; mo.disconnect();
        return n;
      });
      ok(muts === 0, `${tag}: 50 "set hass" with the same theme change nothing in the iframe (${muts} mutations)`);
      // ...and a real theme change still goes through
      const flipped = await page.evaluate(async () => {
        const el = window.__panel, dark = !el.hass.themes.darkMode;
        el.hass = { ...el.hass, themes: { darkMode: dark } };
        return window.__panel.shadowRoot.querySelector("iframe").contentDocument.documentElement.dataset.theme === (dark ? "dark" : "light");
      });
      ok(flipped, `${tag}: a real theme change is still applied`);
      await page.evaluate(() => { const el = window.__panel; el.hass = { ...el.hass, themes: { darkMode: !el.hass.themes.darkMode } }; });
      // the user changes the profile language: the panel redraws itself, without reloading
      await page.evaluate(() => { window.__panel.shadowRoot.querySelector("iframe").contentWindow.__same = true; });
      const speak = (language) => page.evaluate((l) => { const el = window.__panel; el.hass = { ...el.hass, language: l }; }, language);
      const label = () => frame.locator('[data-tab="overview"]').innerText();
      await speak("de"); await wait(200);
      ok((await label()).includes("Kosten"), `${tag}: profile language changed to German`);
      if (narrow) ok(await page.locator("car-costs-panel .bar b").innerText() === "Autokosten", `${tag}: the panel's title follows`);
      await speak("fr"); await wait(200);
      ok((await label()).includes("Costs"), `${tag}: a language that is not translated shows English`);
      await speak("it"); await wait(200);
      ok((await label()).includes("Spese") && await page.evaluate(() => window.__panel.shadowRoot.querySelector("iframe").contentWindow.__same === true), `${tag}: back to Italian, never reloaded`);
      const navBox = await frame.locator("#tabs").boundingBox();
      if (narrow) {
        ok(navBox.y > h - 120, `${tag}: bottom bar on the phone`);
        await page.locator("car-costs-panel #menu").click();
        ok(await page.evaluate(() => window.__menu) === 1, `${tag}: menu button opens Home Assistant's sidebar`);
      } else {
        ok(navBox.x < 40 && navBox.height > 250 && navBox.width < 120, `${tag}: navigation rail on the left (tablet/PC)`);
        const cols = await frame.locator(".v-overview").evaluate((e) => getComputedStyle(e).columnCount);
        ok(cols === "2", `${tag}: content on two columns`);
        ok(await page.locator("car-costs-panel #menu").isHidden(), `${tag}: no menu button when the sidebar is docked`);
      }
      await frame.locator('[data-tab="settings"]:visible').click();
      await wait(400);
      ok(await frame.locator("#logout").count() === 0, `${tag}: no log-out button inside Home Assistant`);
      // phone app: the linked phones and the button to link a new one
      await frame.locator("#phones .dev").first().waitFor({ timeout: 5000 });
      ok((await frame.locator("#phones .dev").first().innerText()).includes("iPhone Anna"), `${tag}: linked phones listed`);
      if (name === "phone" && scheme === "light") { await frame.locator("#phones").scrollIntoViewIfNeeded(); await wait(300); await shot(page, "panel-phone-light-settings-phone"); }
      // the log always opens on "All", even after another filter was used
      await frame.locator('[data-tab="log"]').click(); await wait(200);
      ok(await frame.locator(".chip.on").getAttribute("data-filter") === "all", `${tag}: log opens on "All"`);
      await frame.locator('[data-filter="home"]').click(); await wait(100);
      await frame.locator('[data-tab="settings"]:visible').click(); await frame.locator('[data-tab="log"]').click(); await wait(200);
      ok(await frame.locator(".chip.on").getAttribute("data-filter") === "all", `${tag}: log back on "All" after leaving`);
      // sheets have a close button (PC / tablet)
      await frame.locator("#fab").click(); await wait(500);
      await frame.locator(".sheet .x").click(); await wait(600);
      ok(await frame.locator(".sheet").count() === 0, `${tag}: the ✕ closes the sheet`);
      if (name === "phone" && scheme === "light") {
        const fmt = await frame.locator("html").evaluate(async () => { const m = await import("/car_costs_static/app/i18n.js"); return [m.num(-0.04, 1), m.eur(-0.3), m.pct(-0.01), m.signedEur(-0.2), m.num(-1.26, 1)]; });
        ok(!fmt.slice(0, 4).some((s) => /[-−]/.test(s)) && /1,3/.test(fmt[4]), `${tag}: no "-0" after rounding (${fmt.join(" | ")})`);
      }
      if (name === "tablet") { await frame.locator('#tabs [data-tab="overview"]').click(); await frame.locator('.seg [data-goto="charts"]').click(); await wait(900); await shot(page, `${tag}-charts`); }
      ok(errors.filter((e) => !/Failed to load resource/.test(e)).length === 0, `${tag}: no console errors${errors.length ? " " + errors.join(" | ") : ""}`);
      await context.close();
    }
  }
  // first car: the welcome sheet offers to link a phone, once
  {
    fake.reset();
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: "it-IT" });
    const page = await context.newPage();
    await page.goto(`${fake.url}/host?dark=0&narrow=0`);
    const frame = page.frameLocator("iframe");
    await frame.locator("#hello-go").waitFor({ timeout: 10000 });
    await wait(600); await shot(page, "panel-welcome-phone");
    await frame.locator("#hello-go").click();
    await frame.locator("#ph-go").waitFor();
    ok(true, "welcome: the button opens the link-a-phone form");
    await frame.locator(".sheet.in .x").click(); await wait(700);
    ok(await frame.locator(".sheet").count() === 0, "welcome: ✕ closes it");
    await page.reload(); await frame.locator(".hero").waitFor({ timeout: 10000 }); await wait(800);
    ok(await frame.locator(".sheet").count() === 0, "welcome: shown only once");

    // link a phone: name, cars, permission -> QR + copy
    fake.calls.length = 0;
    await frame.locator('[data-tab="settings"]:visible').click();
    await frame.locator("#phones .qr svg").waitFor();
    ok(await frame.locator("#phones .qr svg").count() === 1, "the panel shows a QR of the app address (no token)");
    ok((await frame.locator("#phones .qr").getAttribute("data-qr")) === "https://demo.ui.nabu.casa/car-costs", "the QR has the app address only");
    await frame.locator("#phones summary").first().click();
    await frame.locator('[data-ph="connect"]').click();
    await frame.locator("#ph-name").fill("iPad Anna");
    await frame.locator('input[name="ph-car"][value="car2"]').uncheck();
    await frame.locator('input[name="ph-perm"][value="view"]').check();
    await wait(400); await shot(page, "panel-connect-form");
    await frame.locator("#ph-go").click();
    await frame.locator(".sheet .qr svg").waitFor();
    const made = fake.calls.find((c) => c.ws === "car_costs/phone_link");
    ok(made && made.msg.name === "iPad Anna" && made.msg.permission === "view" && made.msg.entries.join() === "car1", "link made with the name, the car and the permission chosen");
    await wait(400); await shot(page, "panel-connect-qr");
    await frame.locator("#ph-copy").click(); await wait(200);
    ok(await frame.locator("#toast.in").count() === 1, "Copy confirms with a toast");
    await frame.locator('.sheet [data-close]').last().click(); await wait(600);
    ok((await frame.locator("#phones").innerText()).includes("Waiting") || (await frame.locator("#phones").innerText()).includes("In attesa"), "the unused link is listed as waiting");

    // a request from a phone: accept with permission and cars, or reject
    for (const name of ["iPhone Anna", "Android Luca"]) await fetch(`${fake.url}/api/car_costs/app/request`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
    await frame.locator('[data-tab="log"]').click(); await frame.locator('[data-tab="settings"]:visible').click();
    await frame.locator(".row.req").first().waitFor();
    ok((await frame.locator(".row.req .code").first().innerText()) === "4821" && await frame.locator(".row.req").count() === 2, "waiting requests are listed with their code");
    await wait(300); await shot(page, "panel-requests");
    await frame.locator('[data-ph="accept"]').first().click();
    await frame.locator("#ph-ok").waitFor();
    ok(await frame.locator('input[name="ph-perm"][value="add"]').isChecked() && await frame.locator('input[name="ph-car"]:checked').count() === 2, "accept: \"view and add\" and all cars by default");
    await frame.locator('input[name="ph-perm"][value="edit"]').check();
    await frame.locator('input[name="ph-car"][value="car2"]').uncheck();
    await frame.locator("#ph-ok").click();
    await wait(500);
    const yes = fake.calls.find((c) => c.ws === "car_costs/request_decide" && c.msg.approve);
    ok(yes && yes.msg.permission === "edit" && yes.msg.cars.join() === "car1", "accepted with the permission and the cars chosen");
    await frame.locator('[data-ph="reject"]').first().click(); await wait(500);
    ok(fake.calls.some((c) => c.ws === "car_costs/request_decide" && c.msg.approve === false), "rejected from the panel");
    await frame.locator('[data-notify="mobile_app_anna"]').check(); await wait(300);
    ok(fake.calls.some((c) => c.ws === "car_costs/request_notify" && c.msg.services.join() === "mobile_app_anna"), "the phones to notify can be chosen");

    // a linked phone: rename, change permission, unlink
    // a link still waiting can be shown again (a new identical one replaces it)
    const before = fake.calls.filter((c) => c.ws === "car_costs/phone_link").length;
    await frame.locator('[data-ph="show"]').first().click();
    await frame.locator(".sheet .qr svg").waitFor();
    ok(fake.calls.filter((c) => c.ws === "car_costs/phone_link").length === before + 1 && fake.calls.some((c) => c.ws === "car_costs/phone_remove" && c.msg.invite_id), "\"Mostra link\" shows the link again");
    await frame.locator('.sheet [data-close]').last().click(); await wait(600);
    await frame.locator('[data-ph="device"]').first().click();
    await frame.locator("#ph-save").waitFor();
    await wait(400); await shot(page, "panel-device-sheet");
    await frame.locator("#ph-name").fill("iPhone di Anna");
    await frame.locator('input[name="ph-perm"][value="add"]').check();
    await frame.locator("#ph-save").click(); await wait(500);
    const upd = fake.calls.find((c) => c.ws === "car_costs/phone_update");
    ok(upd && upd.msg.name === "iPhone di Anna" && upd.msg.permission === "add", "rename and permission change are sent");
    await frame.locator('[data-ph="device"]').first().click();
    await frame.locator("#ph-new").click();
    await frame.locator("#ph-go").click();
    await frame.locator(".sheet .qr svg").waitFor();
    ok(fake.calls.filter((c) => c.ws === "car_costs/phone_link").at(-1).msg.replaces === "d1", "\"new phone\" makes a link that replaces the old one");
    await frame.locator('.sheet [data-close]').last().click(); await wait(600);
    await frame.locator('[data-ph="device"]').first().click();
    await frame.locator("#ph-unlink").click();
    await frame.locator(".dialog [data-r='1']").click(); await wait(500);
    ok(fake.calls.some((c) => c.ws === "car_costs/phone_remove" && c.msg.device_id === "d1"), "unlink removes the phone");
    ok((await frame.locator("#phones").innerText()).match(/Nessun telefono/), "the list is empty after unlinking");

    // no external address: warns that the link works at home only
    fake.station.app.external = false;
    await frame.locator('[data-ph="connect"]').click();
    await frame.locator("#ph-name").fill("Local");
    await frame.locator("#ph-go").click();
    await frame.locator(".sheet .qr svg").waitFor();
    ok(await frame.locator(".sheet .warn").count() === 1, "without an external address the link warns it works at home only");
    await context.close();
  }
  // no car yet: welcome screen with the button that opens the setup
  fake.reset(); fake.station.noCars = true;
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, colorScheme: "dark", locale: "it-IT" });
  const page = await context.newPage();
  await page.goto(`${fake.url}/host?dark=1&narrow=1`);
  const frame = page.frameLocator("iframe");
  await frame.locator(".center .btn").waitFor({ timeout: 10000 });
  await wait(500);
  await shot(page, "panel-phone-dark-welcome");
  const href = await frame.locator(".center .btn").getAttribute("href");
  ok(/\/config\/integrations\/dashboard\/add\?domain=car_costs$/.test(href) && await frame.locator(".center .btn").getAttribute("target") === "_top", "welcome screen opens the Car Costs setup");
  await context.close();
  fake.reset();
}

// places on the map: the pins plus what the groups stand for
const onMap = (target) => target.locator(".mapbox:not(.mini) .pin").evaluateAll((pins) => pins.reduce((n, p) => n + (p.classList.contains("cluster") ? Number(p.querySelector("b").textContent) : 1), 0));

// --------------------------------------------- the new map: wide screen, phone, prices
for (const scheme of ["light", "dark"]) {
  console.log(`\n== map on a big screen, ${scheme} ==`);
  fake.reset();
  const context = await browser.newContext({ viewport: { width: 1366, height: 850 }, colorScheme: scheme, locale: "it-IT" });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await openApp(page);
  await page.click('#tabs [data-tab="map"]');
  await page.waitForSelector("#list-chargers .row.place", { state: "attached" });
  await page.locator(".mapbox img.leaflet-tile-loaded").first().waitFor({ timeout: 8000 });
  await wait(900);
  const box = await page.locator(".mapbox").boundingBox(), side = await page.locator(".mapside").boundingBox();
  ok(box.height > 850 * 0.6 && box.width > 700 && Math.abs(side.width - 380) < 2 && side.x > box.x + box.width, `map full height (${Math.round(box.height)} px), the list in a column of ${Math.round(side.width)} px on its right`);
  ok(await page.evaluate(() => document.documentElement.scrollHeight <= innerHeight + 2 && document.querySelector("#maplist").scrollHeight > document.querySelector("#maplist").clientHeight), "the page does not scroll, the list does");
  await shot(page, `${scheme}-42-map-wide`);

  await page.locator('#list-chargers [data-place="mb2"]').click();
  await page.locator(".leaflet-popup .pop").waitFor();
  await wait(600);
  ok((await page.locator(".leaflet-popup .pop b").innerText()).includes("Stadtwerk") && await page.locator('#list-chargers [data-place="mb2"].sel').count() === 1 && await page.locator(".sheet").count() === 0, "list → map: centred on it, its bubble open, no sheet");
  ok(await page.locator(".mapbox .pin.sel").count() === 1 && Number(await page.locator(".mapbox").getAttribute("data-zoom")) >= 16, "its pin stands out");
  await shot(page, `${scheme}-43-map-wide-bubble`);
  await page.click(".leaflet-popup [data-open]");
  await page.locator(".sheet.in #nav-google").waitFor();
  ok(true, "details from the bubble");
  await page.click(".sheet .x"); await page.waitForSelector(".sheet", { state: "detached" });
  await page.click(".leaflet-popup-close-button");
  await page.waitForSelector(".leaflet-popup", { state: "detached" });
  ok(await page.locator("#maplist .row.sel").count() === 0, "bubble closed: nothing selected");

  // map → list
  await filters(page, '[data-rad="25"]'); await wait(900);
  const groups = await page.locator(".mapbox .pin.cluster").count();
  ok(groups >= 1 && await onMap(page) === 10, `at 25 km the near pins are one with their number (${groups} groups)`);
  await shot(page, `${scheme}-44-map-wide-25km`);
  const zoom = Number(await page.locator(".mapbox").getAttribute("data-zoom"));
  await page.locator(".mapbox .pin.cluster").first().click(); await wait(700);
  ok(Number(await page.locator(".mapbox").getAttribute("data-zoom")) > zoom, "a tap on a group comes closer and it opens");
  await filters(page, '[data-rad="10"]'); await wait(900);
  await page.locator('#list-chargers [data-place="mb5"]').click(); await wait(700);
  await page.click(".leaflet-popup-close-button"); await wait(400);
  await page.locator(".mapbox .pin.ch", { hasText: "0,69" }).click(); await wait(600);
  ok((await page.locator(".leaflet-popup .pop b").innerText()).includes("Fern") && await page.locator('#maplist [data-place="mb5"].sel').count() === 1, "map → list: the row of the tapped pin is marked");
  ok(await page.evaluate(() => { const r = document.querySelector("#maplist .row.sel").getBoundingClientRect(), l = document.querySelector("#maplist").getBoundingClientRect(); return r.top >= l.top - 2 && r.bottom <= l.bottom + 2; }), "and scrolled into view");
  await page.click(".leaflet-popup-close-button"); await wait(400);

  // colours, occupied, paid by me
  await filters(page, '[data-rad="5"]'); await wait(300); await filters(page, '[data-rad="10"]'); await wait(900);
  const colours = await page.evaluate(() => [...document.querySelectorAll("#mapview .pin.priced")].map((p) => p.getAttribute("style")));
  ok(colours.some((c) => c.includes("hsl(128")), "the cheapest is green");
  ok((await page.locator('#list-chargers [data-place="mb3"] .badge').innerText()) === "⛔", "an occupied station has its own sign");

  // prices: when, refresh, order, filters, credit
  const updated = await page.locator("#map-updated").innerText();
  ok(/Prezzi aggiornati alle \d\d:\d\d · MobiData BW · Tankerkönig/.test(updated), `"${updated}"`);
  fake.calls.length = 0;
  await page.click("[data-refresh]"); await wait(700);
  ok(fake.calls.some((c) => c.action === "map" && c.query.includes("force=1")), "↻ asks the sources again");
  ok((await page.locator("#fuel-credit").innerText()) === "Daten: Tankerkönig / MTS-K, CC BY 4.0" && (await page.locator(".leaflet-control-attribution").innerText()).includes("MTS-K"), "Tankerkönig is credited");
  const order = () => page.locator("#list-chargers .row.place").evaluateAll((rows) => rows.map((r) => r.dataset.place).join());
  const byPrice = await order();
  await filters(page, '[data-order="km"]');
  ok(byPrice === "mb3,mb2,mb1,mb5,mb4" && await order() === "mb1,mb2,mb3,mb4,mb5", `order by price (${byPrice}) or distance`);
  await filters(page, '[data-order="price"]', '[data-only="free"]');
  ok(await order() === "mb2,mb1,mb5", "only free ones");
  await filters(page, '[data-only="free"]', '[data-only="fit"]');   // free off, suitable on
  ok(await order() === "mb3,mb2,mb1,mb5", "suitable for my car: CCS and Type 2, not the CHAdeMO one");
  await filters(page, '[data-only="all"]', '[data-show="fuel"]'); await wait(200);
  ok(await page.locator("#fuel-credit").count() === 0 && !(await page.locator("#map-updated").innerText()).includes("Tankerkönig"), "without petrol stations no Tankerkönig");
  await filters(page, '[data-show="fuel"]');

  // open tab: asked again by itself (petrol 5 minutes)
  fake.calls.length = 0;
  await page.evaluate(() => { const now = Date.now; Date.now = () => now() + 6 * 60000; });   // six minutes later
  const until = Date.now() + 20000;
  while (!fake.calls.some((c) => c.action === "map") && Date.now() < until) await wait(500);
  ok(fake.calls.some((c) => c.action === "map" && !c.query.includes("force")), "the open map asks again by itself");

  await page.click("[data-full]"); await wait(300);
  const full = await page.locator("#mapslot").boundingBox();
  ok(full.width === 1366 && full.height === 850, "full screen");
  await page.keyboard.press("Escape");
  ok((await page.locator("#mapslot").boundingBox()).width < 1000, "and back");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
  fake.reset();
}

for (const scheme of ["light", "dark"]) {
  console.log(`\n== map on the phone, ${scheme} ==`);
  fake.reset(); fake.station.unplaced = true;
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  await page.click('#tabs [data-tab="map"]');
  await page.waitForSelector("#list-chargers .row.place", { state: "attached" });
  await page.locator(".mapbox img.leaflet-tile-loaded").first().waitFor({ timeout: 8000 });
  await wait(900);
  const box = await page.locator(".mapbox").boundingBox();
  ok(box.height >= 844 * 0.55, `the map takes ${Math.round((box.height / 844) * 100)}% of the screen`);
  ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing sticks out sideways");
  await shot(page, `${scheme}-45-map-phone`);
  await shot(page, `${scheme}-45-map-phone-page`, { fullPage: true });
  await page.click("[data-full]"); await wait(400);
  const full = await page.locator("#mapslot").boundingBox();
  ok(full.width === 390 && full.height === 844, "⛶ full screen on the phone");
  await shot(page, `${scheme}-46-map-full-screen`);
  await page.click("[data-full]"); await wait(300);

  // a price paid at a station whose place nobody knows
  await pullList(page);
  ok((await page.locator("#list-mine").innerText()).includes("Muster") && (await page.locator("#list-mine").innerText()).includes("Posizione sconosciuta"), "a paid price without a position is listed");
  await page.locator("#list-mine .row", { hasText: "Muster" }).click();
  await page.locator(".sheet.in #putonmap").waitFor();
  await page.click("#putonmap");
  await page.locator("#placebar").waitFor({ state: "visible" });
  await wait(900);
  await shot(page, `${scheme}-47-map-put`);
  fake.calls.length = 0;
  await page.locator(".mapbox").click({ position: { x: 90, y: 120 } });
  await page.waitForFunction(() => !document.querySelector("#list-mine")?.innerText.includes("Posizione sconosciuta"), null, { timeout: 8000 });
  const sent = fake.calls.find((c) => c.service === "update_entry")?.data;
  ok(sent?.entry_id === "e4" && sent.latitude > 49 && sent.longitude > 9, "put on the map with one tap");
  ok(await page.locator(".mapbox .pin", { hasText: "0,49" }).count() >= 1 || await page.locator(".mapbox .pin.cluster i").count() >= 1, "and it is on the map");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
  fake.reset();
}

// --------------------------------------------- 0.4.0b3: places of entries, spent and real cost
for (const scheme of ["light", "dark"]) {
  console.log(`\n== places and real cost, ${scheme} ==`);
  fake.reset(); fake.station.unplaced = true;
  const { context, page, errors } = await newPage(scheme);
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 51.6301, longitude: 10.6702 });
  await openApp(page);
  const real = await page.locator("#realcost").innerText();
  ok(["Speso", "Costo reale dei km fatti", "In serbatoio", "29 L", "55", "In batteria", "12,6 kWh"].every((x) => real.includes(x)), `spent, real cost, what is still in tank and battery: ${real.replace(/\n/g, " ")}`);
  await page.locator("#realcost").scrollIntoViewIfNeeded(); await wait(500);
  await shot(page, `${scheme}-50-real-cost`);

  const pay = (await page.locator("#payment").innerText()).replace(/(\d)\.(\d{3})/g, "$1$2");
  ok(["Di tasca tua finora", "3200", "Rate pagate: 2 di 36", "11900", "10900", "12/2029", "Coperta dalla vendita", "7000"].every((x) => pay.includes(x)), `how the car is paid: ${pay.replace(/\n/g, " ")}`);
  ok(/3.?200/.test(await page.locator("#hero-own").innerText()), "own money next to the savings");
  await page.locator("#payment").scrollIntoViewIfNeeded(); await wait(1100);
  ok(await page.locator("#payment .bar i").evaluate((i) => i.style.width) === "23.33%", "progress bar");
  await shot(page, `${scheme}-53-payment`);
  await page.click('#tabs [data-tab="overview"]'); await page.click('.seg [data-goto="charts"]');
  ok(await page.locator("#payment").count() === 1, "the payment card is in the charts too");

  await page.click('#tabs [data-tab="overview"]');
  const origins = await page.locator("#realcost").innerText();
  // 0.5.0rc9: the tank's line splits estimated before / measured after ("4,5 L stimati (computer di bordo) prima del … · 0 L misurati dopo")
  ok(/[\d,]+ L stimati \(computer di bordo\) prima del \d\d\/\d\d/.test(origins) && origins.includes("L misurati dopo") && origins.includes("corrente non contata"), "the estimate says which average, and that no electricity is added");
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  const coffee = page.locator("#coffee");
  ok((await coffee.innerText()).includes("Offrimi un caffè") && await coffee.getAttribute("href") === "https://ko-fi.com/edisonacdc", "buy me a coffee, in the settings");
  await coffee.scrollIntoViewIfNeeded(); await wait(500);
  await shot(page, `${scheme}-54-coffee`);
  await page.click('#tabs [data-tab="overview"]');

  // from the log: put it on the map, with the phone's position
  const openEntry = async (name) => {
    await page.click('#tabs [data-tab="log"]');
    await page.locator(".row[data-open]", { hasText: name }).first().click();
    await page.locator(".sheet.in #d_place").waitFor();
  };
  await openEntry("Ionity");
  await wait(400);
  await shot(page, `${scheme}-51-detail-place`);
  ok((await page.locator("#d_place").innerText()).includes("Metti sulla mappa"), "the entry offers to put it on the map");
  await page.click("#d_place");
  await page.locator("#placebar").waitFor({ state: "visible" });
  await page.waitForSelector("#list-chargers .row.place", { state: "attached" });
  await wait(900);
  await shot(page, `${scheme}-52-placing`);
  fake.calls.length = 0;
  await page.click("#placebar [data-here]");
  await page.locator("#placebar").waitFor({ state: "hidden" });
  await wait(700);
  let sent = fake.calls.find((c) => c.service === "update_entry")?.data;
  ok(sent?.entry_id === "e4" && sent.latitude === 51.6301 && sent.longitude === 10.6702, `"use my position" saves it ${JSON.stringify(sent)}`);

  // a refuel takes a petrol station chosen from the list
  await openEntry("Shell");
  await page.click("#d_place");
  await page.waitForSelector("#list-fuel .row.place", { state: "attached" });
  await pullList(page);
  fake.calls.length = 0;
  await page.locator('#list-fuel [data-place="tk2"]').click();
  await wait(900);
  sent = fake.calls.find((c) => c.service === "update_entry")?.data;
  ok(fake.entry(sent?.entry_id)?.station === "Shell Neudorf" && Math.abs(sent.latitude - 51.615) < 0.001 && await page.locator(".sheet").count() === 0, `a station of the list is where it was ${JSON.stringify(sent)}`);

  // a place found by the name: "is this it?"
  Object.assign(fake.entry("e4"), { latitude: 51.65, longitude: 10.7, place_guess: true });
  await page.reload(); await page.waitForSelector(".hero");
  await openEntry("Ionity");
  await wait(400);
  ok((await page.locator("#placeask").innerText()).includes("È questo il posto?"), "the entry asks about a guessed place");
  await shot(page, `${scheme}-53-is-this-the-place`);
  fake.calls.length = 0;
  await page.click("#d_place_no");
  await page.locator("#placebar").waitFor({ state: "visible" });
  sent = fake.calls.find((c) => c.service === "update_entry")?.data;
  ok(sent?.latitude === null && sent.longitude === null, "no: the place is forgotten and the map waits for the right one");
  await page.click("#placebar [data-cancel]");
  Object.assign(fake.entry("e4"), { latitude: 51.65, longitude: 10.7, place_guess: true });
  await page.reload(); await page.waitForSelector(".hero");
  await openEntry("Ionity");
  fake.calls.length = 0;
  await page.click("#d_place_yes");
  await page.locator(".sheet").waitFor({ state: "detached" });
  sent = fake.calls.find((c) => c.service === "update_entry")?.data;
  ok(sent?.latitude === 51.65 && !fake.entry("e4").place_guess, "yes: confirmed");

  // "my prices" in the map, also without a position
  fake.reset(); fake.station.unplaced = true;
  await page.reload(); await page.waitForSelector(".hero");
  await page.click('#tabs [data-tab="map"]');
  await page.locator('#list-mine [data-put="e4"]').waitFor({ state: "attached" });
  await pullList(page);
  ok((await page.locator("#list-mine").innerText()).includes("Metti sulla mappa") && (await page.locator("#maplist .sec h2").last().innerText()).toLowerCase().includes("i miei prezzi"), "my prices follow the places, with the button where the place is unknown");
  await wait(900);
  await shot(page, `${scheme}-54-my-prices`, { fullPage: true });
  await page.click('#list-mine [data-put="e4"]');
  await page.locator("#placebar").waitFor({ state: "visible" });
  ok(true, "one tap on it and the map waits for the spot");

  // without a linked car, a new entry of today takes the phone's position
  fake.reset(); fake.station.hasCar = false;
  await page.reload(); await page.waitForSelector(".hero");
  await page.click("#fab");
  await page.click('.sheet [data-kind="refuel"]');
  await page.fill("#f_qty", "30"); await page.fill("#f_total", "55");
  fake.calls.length = 0;
  await page.click("#save");
  await page.locator(".sheet").waitFor({ state: "detached" });
  sent = fake.calls.find((c) => c.service === "add_refuel")?.data;
  ok(sent?.phone_latitude === 51.6301 && sent.latitude === undefined, "the phone's position goes along");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
  fake.reset();
}

// --------------------------------------------- 0.4.0b5: charging cards, chargers not answering
for (const scheme of ["light", "dark"]) {
  console.log(`\n== charging cards, ${scheme} ==`);
  fake.reset();
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  const sentTo = (service) => fake.calls.filter((c) => c.service === service).at(-1)?.data;
  const done = () => page.waitForSelector(".sheet", { state: "detached" });
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.click("#card-preset");
  await page.locator(".sheet.in #c_name").waitFor(); await wait(400);
  ok(await page.inputValue("#c_roaming_ac") === "0.75" && await page.inputValue("#c_penalty_ac") === "" && await page.inputValue("#c_grace_ac") === "", "the preset: prices to change, no blocking fee invented");
  await shot(page, `${scheme}-60-card-form`);
  await page.click("#card-save"); await done();
  const card = sentTo("set_charge_card");
  ok(card.price_ac === 0.55 && card.roaming_dc === 0.75 && card.monthly_fee === 0 && card.penalty_ac === null && card.default === true, `saved as shown: ${JSON.stringify(card)}`);
  await page.locator("#cards .row", { hasText: "ADAC e-Charge" }).waitFor();
  await page.locator("#cards").scrollIntoViewIfNeeded(); await wait(400);
  await shot(page, `${scheme}-61-cards`);

  await page.click("#fab"); await page.click('.sheet [data-kind="charge"]');
  await page.locator(".sheet.in #f_card").waitFor();
  ok(await page.inputValue("#f_card") === "c1", "the usual card is proposed");
  await page.fill("#f_station", "Muster Energie"); await page.fill("#f_qty", "16,75");
  ok(await page.inputValue("#f_total") === "12.56" && (await page.locator('[data-seg="card_network"] .on').innerText()).includes("Altro"), "another operator: roaming price");
  await page.fill("#f_station", "Aral pulse Neudorf");
  ok(await page.inputValue("#f_total") === "9.21" && (await page.locator('[data-seg="card_network"] .on').innerText()).includes("propria"), "the card's own network is recognised: its price");
  await page.fill("#f_duration_min", "90");
  await page.locator("#cardLine").scrollIntoViewIfNeeded(); await wait(400);
  await shot(page, `${scheme}-62-charge-with-card`);
  await page.click("#save"); await done();
  const charge = sentTo("add_charge");
  ok(charge.card === "c1" && charge.card_network === "own" && charge.current === "ac" && charge.duration_min === 90 && charge.total_cost === undefined, `Home Assistant works the cost out: ${JSON.stringify(charge)}`);

  await page.click("#fab"); await page.click('.sheet [data-kind="charge"]');
  await page.locator(".sheet.in #f_card").waitFor();
  await page.fill("#f_qty", "10"); await page.fill("#f_total", "4,44"); await page.fill("#f_qty", "11");
  ok(await page.inputValue("#f_total") === "4,44", "a total typed over stays");
  await page.click("#save"); await done();
  ok(sentTo("add_charge").total_cost === 4.44, "and is sent");

  await page.click('#tabs [data-tab="overview"]'); await page.click('.seg [data-goto="charts"]');
  const stats = await page.locator("#cardstats").innerText();
  ok(stats.includes("ADAC e-Charge") && stats.includes("kWh") && stats.includes("/100 km"), `per card: ${stats.replace(/\n/g, " ")}`);
  await page.locator("#cardstats").scrollIntoViewIfNeeded(); await wait(900);
  await shot(page, `${scheme}-63-card-stats`);

  await page.click('#tabs [data-tab="map"]');
  await page.waitForSelector("#list-chargers .row.place", { state: "attached" });
  await page.locator(".mapside[data-state]").waitFor();
  while (await page.locator(".mapside").getAttribute("data-state") !== "open") await page.click(".grip");
  await wait(400);
  const list = await page.locator("#list-chargers").innerText();
  ok(list.includes("💳") && list.includes("pagato 0,49 €/kWh"), `card prices and my own where there is no public one: ${list.replace(/\n/g, " ")}`);
  await page.locator("#list-chargers").scrollIntoViewIfNeeded(); await wait(900);
  await shot(page, `${scheme}-64-map-cards`);
  await page.locator("#list-chargers .row.place", { hasText: "EnBW" }).click();
  await page.locator(".sheet.in #stationfee").waitFor();
  ok((await page.locator(".sheet.in .kv").innerText()).includes("ADAC e-Charge"), "each card's price at the station");
  await wait(400); await shot(page, `${scheme}-65-station`);
  await page.click("#stationfee");
  await page.locator(".sheet.in #sf_min").waitFor();
  await page.fill("#sf_min", "0,1"); await page.fill("#sf_grace", "45");
  await page.click('.sheet.in button[type="submit"]'); await done();
  const fee = sentTo("set_station_penalty");
  ok(fee.station === "EnBW Neudorf" && fee.penalty_per_min === 0.1 && fee.grace_min === 45, "the blocking fee of one station");

  fake.station.chargersDown = true;
  await page.click("#mapbar [data-refresh]");
  await page.locator("#list-chargers .empty").waitFor();
  const down = await page.locator("#maplist").innerText();
  ok(down.split("non sono raggiungibili").length === 2 && down.includes("Nuovo tentativo") && !down.includes("Niente in questo raggio"), `said once, and not as "nothing here": ${down.replace(/\n/g, " ")}`);
  await page.locator("#maplist").scrollIntoViewIfNeeded(); await wait(400);
  await shot(page, `${scheme}-66-chargers-down`);
  fake.station.chargersDown = false;
  // 0.5.1b3: OpenStreetMap not available (GitHub and Overpass down, nothing kept): said, not empty
  fake.station.osmDown = true;
  await page.click("#mapbar [data-refresh]");
  await page.waitForFunction(() => (document.querySelector("#maplist")?.innerText || "").includes("Colonnine OSM"), null, { timeout: 15000 }).catch(() => {});
  const osmDown = (await page.locator("#maplist").innerText()).replace(/\s+/g, " ");
  ok(osmDown.split("Colonnine OSM non disponibili adesso, riprovo tra poco").length === 2 && osmDown.includes("Nuovo tentativo") && !osmDown.includes("Niente in questo raggio"), `OSM down: said once (${osmDown.slice(0, 160)})`);
  await page.locator("#maplist").scrollIntoViewIfNeeded(); await wait(400);
  await shot(page, `${scheme}-66b-osm-down`);
  fake.station.osmDown = false;
  const asked = fake.calls.filter((c) => c.action === "map").length;
  if (scheme === "light") {
    await page.locator("#list-chargers .row.place").first().waitFor({ state: "attached", timeout: 80000 });
    ok(!fake.calls.filter((c) => c.action === "map").slice(asked).at(-1).query.includes("force"), "and asked again by itself after a minute");
  }
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
  fake.reset();
}

// --------------------------------------------- 0.4.0b6: old data of the car, open boot
for (const scheme of ["light", "dark"]) {
  console.log(`\n== old car data, ${scheme} ==`);
  fake.reset(); fake.station.control = true;
  Object.assign(fake.vehicle().car.security, { locked: false, lock_state: "unlocked", data_at: new Date(Date.now() - 40 * 60000).toISOString(), open: ["Bagagliaio"], open_items: [{ name: "Bagagliaio", kind: "trunk" }] });
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  await page.click('#tabs [data-tab="car"]');
  await page.locator("#data-old #wake").waitFor();
  const card = await page.locator("#card-security").innerText();
  ok(["Non bloccata", "Bagagliaio aperto", "Dati delle", "Potrebbe non essere aggiornato", "Aggiorna stato"].every((x) => card.includes(x)), `old data is said, the open boot too: ${card.replace(/\n/g, " ")}`);
  await page.locator("#card-security").scrollIntoViewIfNeeded(); await wait(600);
  await shot(page, `${scheme}-70-old-data`);
  await page.click("#wake");
  await page.locator("#data-old").waitFor({ state: "detached", timeout: 9000 });
  ok(fake.calls.filter((c) => c.action === "command").map((c) => c.body.command).join() === "refresh", "one wake-up asked");
  await page.locator("#card-security .lockstate.locked").waitFor({ timeout: 9000 });
  ok(await page.locator("#data-at").count() === 1, "fresh data keeps its time, without the warning");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
  fake.reset();
}

// --------------------------------------------- the Car tab, the Map tab, receipt photos (phone)
const go = (page, tab) => page.click(`#tabs [data-tab="${tab}"]`);
const yes = async (page) => { await page.locator(".dialog.in [data-r='1']").click(); await page.locator(".dialog").waitFor({ state: "detached" }); };
const closed = (page) => page.waitForSelector(".sheet", { state: "detached" });
const commands = () => fake.calls.filter((c) => c.action === "command").map((c) => c.body);
const toastSays = (page, text) => page.waitForFunction((x) => document.querySelector("#toast.in")?.textContent.includes(x), text, { timeout: 6000 });

for (const scheme of ["light", "dark"]) {
  console.log(`\n== car and map, ${scheme} ==`);
  fake.reset();
  const { context, page, errors } = await newPage(scheme);
  const S = (n) => `${scheme}-${n}`;
  const receipt = await receiptJpeg(context);
  const outside = [];
  page.on("request", (r) => { if (!r.url().startsWith(fake.url) && !/^(data|blob):/.test(r.url())) outside.push(r.url()); });

  // no car device chosen: no new tab
  fake.station.hasCar = false;
  await openApp(page);
  ok(await page.locator('#tabs [data-tab="car"]').isHidden(), "without a car device there is no Car tab");
  fake.station.hasCar = true;
  await page.reload(); await page.waitForSelector(".hero");

  // read only without the permission
  await go(page, "car");
  await page.waitForSelector("#card-battery");
  await settle(page, 900);
  ok(await page.locator(".note.readonly").count() === 1 && await page.locator("#carview [data-cmd]").count() === 0 && await page.locator("#car-limit").count() === 0, "no permission: the Car tab is read only");
  ok(await page.locator("#car-picture img").count() === 1, "the car's picture is shown");
  const battery = await page.locator("#card-battery").innerText();
  ok(battery.includes("62%") && battery.includes("Pronta") && battery.includes("34 km") && battery.includes("80 %"), "battery: level, state, electric range, limit");
  ok((await page.locator("#card-range").innerText()).includes("574 km") && (await page.locator("#card-security").innerText()).includes("Finestrino"), "range and the open window");
  ok((await page.locator("#card-position").innerText()).includes("2,3"), "distance from home");
  ok(await page.locator("#car-photo").count() === 0, "a phone can not change the car's photo");
  await shot(page, S("20-car-readonly"));

  // with the permission
  fake.station.control = true;
  await page.reload(); await page.waitForSelector("#tabs"); await go(page, "car");
  await page.waitForSelector('[data-cmd="charge_start"]');
  await settle(page, 900);
  await shot(page, S("20-car"));
  await shot(page, S("20-car-full"), { fullPage: true });
  await page.click('[data-cmd="charge_start"]');
  await page.locator(".dialog.in").waitFor(); await wait(300);
  await shot(page, S("21-car-confirm"));
  await page.locator(".dialog.in [data-r='0']").click(); await page.locator(".dialog").waitFor({ state: "detached" });
  ok(commands().length === 0, "starting a charge asks first; cancel sends nothing");
  await page.click('[data-cmd="charge_start"]'); await yes(page);
  await page.locator('[data-cmd="charge_start"].busy').waitFor({ timeout: 2000 });
  ok((await page.locator('[data-cmd="charge_start"]').innerText()).includes("corso") && await page.locator('[data-cmd="charge_stop"]').isDisabled(), "\"in progress\" until the car changes");
  await page.locator("#card-battery .s-charging").waitFor({ timeout: 9000 });
  ok(await page.locator("#card-battery.charging").count() === 1 && await page.locator('[data-cmd="charge_start"].busy').count() === 0, "charging: animation, the button is free again");
  const sent = commands()[0];
  ok(sent.command === "charge_start" && Object.keys(sent).sort().join() === "command,config_entry_id", "only the command and the car are sent");
  ok((await page.locator("#card-battery").innerText()).includes("3,6 kW") && (await page.locator("#card-battery").innerText()).includes("2 h 15 min"), "power and time left");
  await wait(600); await shot(page, S("22-car-charging"));

  // the slider
  await page.locator("#car-limit").evaluate((e) => { e.value = "90"; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); });
  await page.waitForFunction(() => document.querySelector("#car-limit")?.value === "90" && !document.querySelector("#car-limit").disabled, null, { timeout: 9000 });
  ok(commands().some((c) => c.command === "charge_limit" && c.value === 90), "charge limit set with the slider");

  // climate needs no question
  await page.click('[data-cmd="climate_on"]');
  await wait(300);
  ok(await page.locator(".dialog").count() === 0 && commands().some((c) => c.command === "climate_on"), "climate: no question");

  // unlock: the code, always a question, never kept
  const before = commands().length;
  await page.click('[data-cmd="unlock"]');
  await toastSays(page, "codice");
  ok(commands().length === before, "unlocking without the code sends nothing");
  await page.fill("#car-code", "9999");
  await page.click('[data-cmd="unlock"]'); await yes(page);
  await toastSays(page, "codice errato");
  ok(await page.locator("#car-code").inputValue() === "", "a wrong code: clear message, the field is emptied");
  await page.fill("#car-code", "1234");
  await page.click('[data-cmd="unlock"]'); await yes(page);
  await page.locator(".lockstate.unlocked").waitFor({ timeout: 9000 });
  ok(commands().at(-1).code === "1234", "unlocked with the code");
  ok(await page.evaluate(() => !JSON.stringify([{ ...localStorage }, { ...sessionStorage }]).includes("1234") && !document.body.innerHTML.includes('value="1234"')), "the code is not stored anywhere");
  await page.locator("#card-security").scrollIntoViewIfNeeded(); await wait(300);
  await shot(page, S("23-car-security"));

  // the position opens the map
  await page.locator("#card-position [data-where]").click();
  await page.waitForSelector("#list-chargers .row.place", { state: "attached" });
  await page.locator(".mapbox img.leaflet-tile-loaded").first().waitFor({ timeout: 8000 });
  await settle(page, 900);
  await shot(page, S("30-map"));
  await shot(page, S("30-map-full"), { fullPage: true });
  await pullList(page);
  ok(await page.locator("#list-chargers .row.place").count() === 5 && await page.locator("#list-fuel .row.place").count() === 3, "chargers and petrol stations listed (10 km)");
  ok((await page.locator("#list-chargers .row.best").innerText()).includes("Ladepark") && (await page.locator("#list-fuel .row.best").innerText()).includes("Shell"), "the cheapest is marked (a closed station does not count)");
  ok((await page.locator("#list-chargers").innerText()).includes("non letto") && (await page.locator("#list-chargers").innerText()).includes("pagato"), "no price published / the price I paid");
  ok(await page.locator("#list-mine .row").count() === 1 && await page.locator(".leaflet-control-attribution").innerText().then((x) => x.includes("OpenStreetMap")), "my prices and the map's attribution");
  ok(await onMap(page) === 10, `every place is on the map, alone or in a group (${await onMap(page)})`);
  await filters(page, '[data-fuel="diesel"]');
  ok((await page.locator("#list-fuel .row.best .p").innerText()).includes("1,609"), "diesel prices on request");
  await filters(page, '[data-fuel="e10"]', '[data-show="fuel"]');
  ok(await page.locator("#list-fuel").count() === 0 && await page.locator(".mapbox .pin.fuel").count() === 0, "filter: petrol stations off");
  await filters(page, '[data-show="fuel"]');
  await filters(page, '[data-rad="5"]');
  await page.waitForFunction(() => document.querySelectorAll("#list-chargers .row.place").length === 4);
  ok(fake.calls.some((c) => c.action === "map" && c.query.includes("radius=5")), "radius 5 km");
  await pullList(page, "closed");
  await page.click('[data-center="home"]'); await wait(400);
  ok(fake.calls.some((c) => c.action === "map" && c.query.includes("center=home")), "centred on home on request");

  // a point: navigate, record here with a receipt photo
  await pullList(page);
  await page.locator('#list-chargers [data-place="mb1"]').click();
  await page.locator(".sheet.in #record").waitFor(); await wait(400);
  await shot(page, S("31-map-point"));
  ok((await page.locator("#nav-apple").getAttribute("href")).startsWith("https://maps.apple.com/?daddr=51.6") && (await page.locator("#nav-google").getAttribute("href")).includes("google.com/maps/dir"), "navigate with Apple or Google Maps");
  await page.click("#record");
  await page.waitForSelector("#f_qty");
  ok((await page.locator("#f_station").inputValue()).startsWith("EnBW Neudorf"), "record here: the station is filled in");
  await page.fill("#f_qty", "10");
  ok(await page.locator("#f_total").inputValue() === "5.90", "record here: the total follows the price");
  await page.setInputFiles("#f_photo", receipt);
  await toastSays(page, "Foto");
  await page.waitForSelector("#save"); await wait(500);
  ok(await page.locator("#f_qty").inputValue() === "10", "a photo does not overwrite what was typed");
  await shot(page, S("32-record-here"));
  await page.click("#save"); await page.waitForSelector("#toast.in"); await wait(500);
  const rec = fake.calls.findLast((c) => c.service === "add_charge").data;
  ok(rec.location === "public" && rec.image && rec.latitude > 49 && rec.longitude > 9 && rec.total_cost === 5.9, "saved with photo, place and amount");
  ok(await page.locator("#tabs").isVisible(), "back in the app");

  // photo in a form by hand: only empty fields are filled
  await closed(page).catch(() => {});
  await go(page, "overview");
  await page.click("#fab"); await page.waitForSelector(".choice");
  await page.click('[data-kind="refuel"]'); await page.waitForSelector("#f_photo", { state: "attached" });
  await page.fill("#f_total", "50");
  await page.setInputFiles("#f_photo", receipt);
  await page.waitForFunction(() => document.querySelector("#f_qty")?.value.includes("38"), null, { timeout: 9000 });
  ok(await page.locator("#f_total").inputValue() === "50" && (await page.locator("#f_station").inputValue()).includes("Beispielhausen"), "photo: empty fields filled, the typed amount stays");
  await wait(400); await shot(page, S("33-form-photo"));
  await page.locator(".sheet.in .x").click(); await closed(page);

  // an entry already saved: add and remove its photo
  await go(page, "log");
  await page.locator('[data-open="e2"]').click(); await page.waitForSelector("#d_photo", { state: "attached" });
  await page.setInputFiles("#d_photo", receipt);
  await closed(page);
  const added = fake.calls.findLast((c) => c.service === "update_entry").data;
  ok(added.entry_id === "e2" && added.image.includes("photo.jpg") && Object.keys(added).length === 3 && fake.calls.some((c) => c.read === false), "add a photo to a saved entry (not read again)");
  await settle(page, 400);
  await page.locator('[data-open="e2"]').click(); await page.waitForSelector("#d_nophoto"); await wait(600);
  await shot(page, S("34-detail-photo"));
  await page.click("#d_nophoto"); await yes(page); await closed(page);
  ok(fake.calls.findLast((c) => c.service === "update_entry").data.image === null, "remove the photo");

  // a recognised charge waiting to be confirmed
  fake.addConfirm();
  await page.reload(); await page.waitForSelector(".hero"); await settle(page, 600);
  ok((await page.locator(".banner").innerText()).includes("12,4 kWh"), "a charge to confirm is shown on the overview");
  await shot(page, S("35-confirm-banner"));
  await page.click(".banner"); await page.waitForSelector("#fine"); await wait(500);
  await shot(page, S("35-confirm-detail"));
  await page.click("#fine"); await closed(page); await wait(400);
  const fine = fake.calls.findLast((c) => c.service === "update_entry").data;
  ok(fine.entry_id === "a0f1e2d3c4" && Object.keys(fine).length === 2 && await page.locator(".banner").count() === 0, "\"that's fine\" confirms it");
  fake.reset(); fake.addConfirm(); fake.station.control = true;
  fake.station.aiResult = { kind: "charge", kwh: 12.6, total_cost: 7.1, date: null, station: "EnBW Neudorf", image: "media-source://media_source/local/car_costs/r.jpg", complete: true };
  await page.reload(); await page.waitForSelector(".banner"); await page.click(".banner");
  await page.waitForSelector("#d_photo", { state: "attached" });
  await page.setInputFiles("#d_photo", receipt);
  await page.waitForSelector("#f_total", { timeout: 9000 });
  ok(await page.locator("#f_total").inputValue() === "7.1" && await page.locator("#f_qty").inputValue() === "12.6", "add the receipt: its numbers, to be checked");
  await page.click("#save"); await closed(page);
  const merged = fake.calls.findLast((c) => c.service === "update_entry").data;
  ok(merged.entry_id === "a0f1e2d3c4" && merged.image.includes("r.jpg") && merged.total_cost === 7.1 && !fake.calls.some((c) => c.service === "add_charge"), "the same entry is completed, no duplicate");

  ok(outside.length === 0, `the phone talks only to Home Assistant${outside.length ? " " + outside.slice(0, 3).join(" ") : ""}`);
  const bad = errors.filter((e) => !/Failed to load resource/.test(e));
  ok(bad.length === 0, `no console errors${bad.length ? " " + bad.join(" | ") : ""}`);
  await context.close();
}

// ------------------------------------------------- the same in Home Assistant's panel: live, reset
for (const [name, w, h, narrow] of [["phone", 390, 844, 1], ["tablet", 1180, 820, 0]]) {
  for (const scheme of ["light", "dark"]) {
    const tag = `panel-car-${name}-${scheme}`;
    console.log(`\n== ${tag} ==`);
    fake.reset();
    const context = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: name === "phone" ? 2 : 1, isMobile: name === "phone", hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    const page = await context.newPage();
    const errors = [];
    page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(m.text()); });
    page.on("pageerror", (e) => errors.push(e.message));
    await page.addInitScript(() => localStorage.setItem("car_costs_welcome", "1"));
    await page.goto(`${fake.url}/host?dark=${scheme === "dark" ? 1 : 0}&narrow=${narrow}`);
    const frame = page.frameLocator("iframe");
    await frame.locator(".hero").waitFor({ timeout: 10000 });
    await frame.locator('#tabs [data-tab="car"]').click();
    await frame.locator('[data-cmd="charge_start"]').waitFor();
    await wait(1300);
    ok(await page.evaluate(() => window.__subs.active) === 1, `${tag}: subscribed to the car`);
    await shot(page, `${tag}`);
    fake.vehicle().car.battery.level = 77; fake.vehicle().version++;
    await frame.locator("#card-battery .gauge b", { hasText: "77%" }).waitFor({ timeout: 2000 });
    ok(true, `${tag}: a change in Home Assistant arrives by itself`);
    if (name === "phone" && scheme === "light") {
      await frame.locator('[data-cmd="lock"]').scrollIntoViewIfNeeded();
      await frame.locator("#car-code").fill("1234");
      await frame.locator('[data-cmd="unlock"]').click();
      await frame.locator(".dialog [data-r='1']").click();
      await frame.locator(".lockstate.unlocked").waitFor({ timeout: 5000 });
      await frame.locator("#activity summary").click();
      ok((await frame.locator("#activity").innerText()).includes("Anna"), `${tag}: the activity says who did what`);
      const receipt = await receiptJpeg(context);
      await frame.locator("#car-photo").setInputFiles(receipt);
      await frame.locator('[data-photo="remove"]').waitFor({ timeout: 5000 });
      ok(fake.calls.some((c) => c.action === "photo POST"), `${tag}: an own photo of the car`);
    }
    await frame.locator('#tabs [data-tab="map"]').click();
    await frame.locator("#list-chargers .row.place").first().waitFor({ state: "attached" });
    await frame.locator(".mapbox img.leaflet-tile-loaded").first().waitFor({ timeout: 8000 });
    ok(await page.evaluate(() => window.__subs.active) === 0, `${tag}: leaving the tab ends the subscription`);
    await wait(1300); await shot(page, `panel-map-${name}-${scheme}`);
    await frame.locator('#tabs [data-tab="car"]').click();
    await frame.locator("#card-battery").waitFor(); await wait(300);
    ok(await page.evaluate(() => window.__subs.active) === 1 && await frame.locator(".mapbox.mini").count() === 1, `${tag}: back on the car: one subscription, one small map`);

    if (name === "phone" && scheme === "light") {
      await frame.locator('[data-tab="settings"]:visible').click();
      await frame.locator("#reset").scrollIntoViewIfNeeded(); await wait(500);
      await shot(page, "panel-reset");
      await frame.locator("#reset-go").click();
      await frame.locator(".dialog.in [data-r='0']").click(); await wait(500);
      ok(!fake.calls.some((c) => c.ws === "car_costs/reset_home"), "reset home charging: cancel does nothing");
      const from = await page.evaluate(() => { const d = new Date(); d.setDate(d.getDate() - 10); return d.toISOString().slice(0, 10); });
      await frame.locator("#reset-from").fill(from);
      await frame.locator("#reset-go").click();
      await frame.locator(".dialog.in [data-r='1']").click();
      await frame.locator("#toast.in").waitFor();
      const reset = fake.calls.find((c) => c.ws === "car_costs/reset_home");
      ok(reset && reset.msg.from_date === from && reset.msg.config_entry_id === "car1", "reset home charging from a date");
      // the phone permission "Command the car", off unless chosen
      await frame.locator("#phones summary").first().click();
      await frame.locator('[data-ph="connect"]').click();
      await frame.locator("#ph-name").fill("iPad");
      ok(!(await frame.locator("#ph-control").isChecked()), "\"Command the car\" is off by default");
      await frame.locator("#ph-control").check();
      await frame.locator(".sheet.in").screenshot({ path: path.join(OUT, "panel-phone-control.png") });
      await frame.locator("#ph-go").click(); await frame.locator(".sheet .qr svg").waitFor();
      ok(fake.calls.find((c) => c.ws === "car_costs/phone_link").msg.control === true, "the permission goes with the link");
      // the notice "charge finished" opens its entry
      fake.addConfirm();
      await page.goto(`${fake.url}/host?dark=0&narrow=1&receipt=a0f1e2d3c4`);
      await page.frameLocator("iframe").locator("#fine").waitFor({ timeout: 10000 });
      ok(!page.url().includes("receipt"), "the notice opens the charge, ready for its receipt");
    }
    const bad = errors.filter((e) => !/Failed to load resource/.test(e));
    ok(bad.length === 0, `${tag}: no console errors${bad.length ? " " + bad.join(" | ") : ""}`);
    await context.close();
  }
}
fake.reset();

// --------------------------------------------- 0.5.0b1: another country, its sources and fuels
for (const scheme of ["light", "dark"]) {
  console.log(`\n== the map in Italy, ${scheme} ==`);
  fake.reset();
  fake.station.italy = true;
  fake.station.ocmBad = scheme === "light";   // 0.5.1b1: a refused Open Charge Map key
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  await page.click('#tabs [data-tab="map"]');
  await page.waitForSelector("#list-fuel .row.place", { state: "attached" });
  await page.click("#mapview .pills");
  await page.locator(".sheet.in.filtersheet").waitFor();
  const chips = await page.locator(".filtersheet [data-fuel]").evaluateAll((all) => all.map((c) => c.dataset.fuel).join());
  ok(chips === "e5,diesel,lpg,cng" && await page.locator('.filtersheet [data-fuel="e5"].on').count() === 1, `only the fuels found here, petrol for E10 (${chips})`);
  await page.click(".sheet .x"); await page.waitForSelector(".sheet", { state: "detached" });
  await pullList(page);
  const list = await page.locator("#list-fuel").innerText();
  ok(list.includes("IT · MIMIT") && list.includes(`Estrazione del ${YESTERDAY_DM}`) && list.includes("1,719 €"), `country, source, currency and time of each price: ${list.replace(/\n/g, " ")}`);
  ok(new RegExp(`Estrazione del ${YESTERDAY_DM} · MIMIT`).test(await page.locator("#map-updated").innerText()), "the bar says the day of the extraction");
  const all = await page.locator("#maplist").innerText();
  // 0.5.1b1: no national source of chargers and no key: OpenStreetMap's stations, without prices
  const chargerList = await page.locator("#list-chargers").innerText();
  ok(await page.locator("#list-chargers .row.place").count() === 4 && chargerList.includes("Ricarica Esempio") && chargerList.includes("AC 22 kW") && chargerList.includes("DC 50 kW"), `OpenStreetMap's charging stations with plugs and power: ${chargerList.replace(/\n/g, " ")}`);
  ok(chargerList.includes("Posizione da OpenStreetMap · prezzo non disponibile in questo paese") && chargerList.includes("IT · OpenStreetMap") && chargerList.includes("Solo per clienti"), "each says where it comes from and that there is no price in Italy");
  ok(!all.includes("Nessuna fonte") && !all.includes("Nessuna colonnina"), "no 'no source' note");
  const osmPump = await page.locator('#list-fuel [data-place="osmn9"]').innerText();
  ok(osmPump.includes("Benzina Demo") && osmPump.includes("Posizione da OpenStreetMap"), `a petrol station only OpenStreetMap knows: ${osmPump.replace(/\n/g, " ")}`);
  if (scheme === "light") ok((await page.locator("#map-ocm-key").innerText()).includes("rifiutato la chiave") && (await page.locator("#map-ocm-key a").getAttribute("href")).includes("openchargemap.org"), "a refused OCM key: said, with where to make a new one, and the map is full");
  else ok(await page.locator("#map-ocm-key").count() === 0, "no key note when nothing was refused");
  ok((await page.locator("#source-credits").innerText()).includes("IODL 2.0") && (await page.locator("#source-credits").innerText()).includes("ODbL") && (await page.locator(".leaflet-control-attribution").innerText()).includes("MIMIT") && (await page.locator(".leaflet-control-attribution").innerText()).includes("contributors, ODbL") && await page.locator("#fuel-credit").count() === 0, "the sources are credited on the map, OpenStreetMap with ODbL, Tankerkönig is not");
  await page.locator("#maplist").scrollIntoViewIfNeeded(); await wait(900);
  await shot(page, `${scheme}-70-map-italy`);
  await filters(page, '[data-only="fit"]'); await wait(200);
  const fitting = await page.locator("#list-chargers .row.place").evaluateAll((all) => all.map((b) => b.dataset.place).sort().join());
  ok(fitting === "osmn1,osmn2,osmn4", `"fits my car" uses OpenStreetMap's sockets (${fitting})`);
  await filters(page, '[data-only="fit"]'); await wait(200);
  await page.locator('#list-chargers [data-place="osmn1"]').click();
  await page.locator(".sheet.in .kv").waitFor();
  const osmSheet = await page.locator(".sheet.in .kv").innerText();
  ok(osmSheet.includes("4× Type 2") && osmSheet.includes("24/7") && osmSheet.includes("prezzo non disponibile in questo paese") && osmSheet.includes("ODbL"), `an OpenStreetMap station: ${osmSheet.replace(/\n/g, " ")}`);
  await page.click(".sheet .x"); await page.waitForSelector(".sheet", { state: "detached" });
  await filters(page, '[data-fuel="cng"]'); await wait(200);
  ok((await page.locator('#list-fuel [data-place="it2"] .p').innerText()).includes("1,459"), "CNG");
  await page.locator('#list-fuel [data-place="it1"]').click();
  await page.locator(".sheet.in .kv").waitFor();
  const sheet = await page.locator(".sheet.in .kv").innerText();
  ok(sheet.includes("0,729 €/L") && sheet.includes("servito 1,939") && sheet.includes("IT · MIMIT"), `the station: ${sheet.replace(/\n/g, " ")}`);
  await wait(400); await shot(page, `${scheme}-71-station-italy`);
  await page.click(".sheet .x"); await page.waitForSelector(".sheet", { state: "detached" });
  await page.click('#tabs [data-tab="overview"]'); await wait(300); // on the map the phone has no gear: back to Spese first
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.locator("#sources").scrollIntoViewIfNeeded(); await wait(600);
  const info = await page.locator("#sources").innerText();
  ok(info.includes("MIMIT") && info.includes("ok alle") && info.includes("IODL 2.0") && info.includes("OpenStreetMap") && info.includes("ODbL 1.0") || info.includes("ODbL"), "settings list every source with its state and credit");
  const table = await page.locator("#coverage").innerText();
  const italyRow = await page.locator('#coverage [data-country="IT"]').innerText();
  ok(/IT · Italia/.test(italyRow) && italyRow.includes("MIMIT") && italyRow.includes("nessuna registrazione necessaria") && italyRow.includes("OpenStreetMap"), `Italy: prices of MIMIT, stations of OpenStreetMap, no sign-up: ${italyRow.replace(/\n/g, " ")}`);
  const germanyRow = await page.locator('#coverage [data-country="DE"]').innerText();
  ok(germanyRow.includes("Tankerkönig: aggiungi la chiave gratuita per i prezzi") && germanyRow.includes("MobiData BW") && !germanyRow.includes("nessuna registrazione"), `Germany: a free key for fuel prices: ${germanyRow.replace(/\n/g, " ")}`);
  ok(table.includes("Altri paesi") && (await page.locator('#coverage [data-country="AT"]').innerText()).includes("prezzo no"), "every country, and the others, without promises");
  const keys = await page.locator("#keys").innerText();
  ok(keys.toLowerCase().includes("facoltativo: più dettagli") && keys.includes("Tankerkönig") && keys.includes(scheme === "light" ? "chiave OCM non valida" : "nessuna chiave"), `the keys are optional: ${keys.replace(/\n/g, " ")}`);
  await page.locator("#coverage").scrollIntoViewIfNeeded(); await wait(500);
  await shot(page, `${scheme}-73-coverage`);
  await page.locator("#sources").scrollIntoViewIfNeeded(); await wait(400);
  await shot(page, `${scheme}-72-sources`);
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
fake.reset();

// --------------------------------------------- 0.5.0b2: a busy AI service
for (const scheme of ["light", "dark"]) {
  console.log(`\n== a busy receipt service, ${scheme} ==`);
  fake.reset();
  const { context, page, errors } = await newPage(scheme);
  await context.addInitScript(() => { globalThis.CC_RETRY_WAITS = [900, 900, 900]; });
  const receipt = await receiptJpeg(context);
  await openApp(page);
  const reads = () => fake.calls.filter((c) => c.path?.includes("/receipt/"));
  const scan = async () => { await page.click("#fab"); await page.waitForSelector("#scanfile"); await page.setInputFiles("#scanfile", receipt); };

  fake.station.busy = 2;
  let before = reads().length;
  await scan();
  await page.locator("#scantext", { hasText: "riprovo… (2/3)" }).waitFor({ timeout: 8000 });
  ok((await page.locator("#scantext").innerText()).startsWith("Google è occupato"), "it says it is trying again");
  await shot(page, `${scheme}-80-busy-retrying`);
  await page.waitForSelector("#f_qty");
  let made = reads().slice(before);
  ok(made.length === 3 && made.every((c) => c.once) && !made[0].again && made.slice(1).every((c) => c.again?.endsWith("busy.jpg")), `503, 503, read: the same photo, uploaded once ${made.length}`);
  await page.keyboard.press("Escape"); fake.station.pending = [];
  await page.waitForSelector(".sheet", { state: "detached" });

  fake.station.busy = 4;
  before = reads().length;
  await scan();
  await page.locator("#again").waitFor({ timeout: 10000 });
  const why = await page.locator("#scanwhy").innerText();
  ok(why.startsWith("Il servizio che legge gli scontrini è occupato") && !/[{}]|503/.test(why), `503 four times: plain words ${why}`);
  ok(reads().length - before === 4 && await page.locator("#manual").count() === 1 && await page.locator("#discard").count() === 1, "try again, by hand, or discard");
  await settle(page, 500);
  await shot(page, `${scheme}-81-busy-failed`);
  await page.keyboard.press("Escape");
  await page.waitForSelector(".sheet", { state: "detached" });
  await page.click("#fab");
  await page.locator("[data-pending]").waitFor();
  await wait(500); await shot(page, `${scheme}-82-busy-waiting`);
  await page.click("[data-pending]");
  before = reads().length;
  await page.click("#again");
  await page.waitForSelector("#f_qty");
  made = reads().slice(before);
  ok(made.length === 1 && made[0].again?.endsWith("busy.jpg"), "closed and reopened: try again reads the photo that waited");
  await page.keyboard.press("Escape");
  await page.waitForSelector(".sheet", { state: "detached" });

  fake.station.busy = 4;
  await scan();
  await page.locator("#manual").waitFor({ timeout: 10000 });
  await page.click("#manual");
  await page.fill("#f_qty", "30"); await page.fill("#f_total", "50");
  await page.click("#save");
  await page.waitForSelector(".sheet", { state: "detached" });
  ok(fake.calls.findLast((c) => c.service === "add_refuel").data.image?.endsWith("busy.jpg"), "typed by hand: the photo stays attached");
  await page.click("#fab");
  await page.locator("[data-pending]").click();
  await page.click("#discard");
  await page.waitForSelector(".sheet", { state: "detached" });
  ok(reads().at(-1).discard?.endsWith("busy.jpg"), "the photo can be thrown away");
  const real = errors.filter((e) => !e.includes("422"));
  ok(real.length === 0, `no errors ${real.join(" | ")}`);
  await context.close();
}

// --------------------------------------------- 0.5.0b2: where the car was parked
for (const scheme of ["light", "dark"]) {
  console.log(`\n== the parked car, ${scheme} ==`);
  fake.reset();
  fake.station.control = true;
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  const look = async (change) => {
    Object.assign(fake.vehicle().car.location, change);
    await page.reload(); await page.waitForSelector("#tabs");
    await page.click('#tabs [data-tab="car"]');
    await page.waitForSelector("#card-position #where");
    await page.locator("#card-position").scrollIntoViewIfNeeded();
    await settle(page, 900);
    return page.locator("#card-position").innerText();
  };
  let card = await look({});
  ok(card.includes("a 2,3 km da casa") && card.includes("Parcheggiata qui alle 00:05"), `parked, with its time: ${card.replace(/\n/g, " ")}`);
  ok((await page.locator("#position-maps").getAttribute("href")).includes("51.621,10.662"), "open in Maps with the coordinates");
  ok((await page.locator(".minimap .pin.car .at").innerText()) === "00:05", "the car on the small map shows the time");
  await shot(page, `${scheme}-83-parked`);
  card = await look({ home: true, km_home: 0, lat: 51.6, lon: 10.65 });
  ok(card.includes("A casa") && !card.includes("0,0 km"), "at home, not 0,0 km from it");
  card = await look({ home: false, km_home: 12.4, address: "Via Prova, Borgo Esempio", stale: true });
  ok(card.includes("Via Prova, Borgo Esempio") && card.includes("12,4 km") && card.includes("Posizione non ancora aggiornata da Acme"), `address, distance, not yet updated: ${card.replace(/\n/g, " ")}`);
  await shot(page, `${scheme}-84-parked-address`);
  card = await look({ status: "driving", stale: false });
  ok(card.includes("In viaggio – ultima posizione di parcheggio alle 00:05"), "on the road");
  await shot(page, `${scheme}-85-driving`);
  const before = fake.calls.filter((c) => c.action === "command").length;
  await page.click("#position-refresh");
  await page.locator("#position-refresh:disabled", { hasText: "tra 10 min" }).waitFor({ timeout: 9000 });
  const asked = fake.calls.filter((c) => c.action === "command").slice(before);
  ok(asked.length === 1 && asked[0].body.command === "refresh", "update position: one refresh, then not for 10 minutes");
  await page.click('#tabs [data-tab="map"]');
  await page.locator(".mapbox:not(.mini) .pin.car .at").waitFor({ timeout: 8000 });
  ok(/^\d\d:\d\d$/.test(await page.locator(".mapbox:not(.mini) .pin.car .at").innerText()), "the car on the map shows the time");
  await settle(page, 900);
  await shot(page, `${scheme}-86-map-car`);
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
fake.reset();

// --------------------------------------------- 0.5.0b3: places of my own, cards switched off
for (const scheme of ["light", "dark"]) {
  console.log(`\n== places of my own and cards switched off, ${scheme} ==`);
  fake.reset();
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  const sentTo = (service) => fake.calls.filter((c) => c.service === service).at(-1)?.data;
  const done = () => page.waitForSelector(".sheet", { state: "detached" });
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.click("#card-preset");
  await page.locator(".sheet.in #c_name").waitFor(); await wait(400);
  ok(await page.isChecked("#c_active"), "a new card is active");
  await page.click("#card-save"); await done();
  fake.addUnknown();
  await page.reload(); await page.waitForSelector(".hero");
  ok((await page.locator("[data-askwhere]").innerText()).includes("Dove hai caricato?"), "home asks where the charge was");
  await wait(900); await shot(page, `${scheme}-87-where-banner`);

  await page.click('#tabs [data-tab="map"]');
  await page.locator("#list-chargers .row").first().waitFor({ state: "attached" });
  await pullList(page);
  const own = page.locator('#list-chargers [data-place="owna0f1e2d3c4"]');
  let text = (await own.innerText()).replace(/\n/g, " ");
  ok(text.includes("Colonnina sconosciuta") && text.includes("0,460 € 💶") && text.includes("più conveniente senza tessera") && text.includes("Dalle tue ricariche"), `my own place with what I paid: ${text}`);
  const all = await page.locator("#list-chargers .row").count();
  await settle(page, 900); await shot(page, `${scheme}-88-map-own`, { fullPage: true });
  await filters(page, '[data-only="priced"]');
  const some = await page.locator("#list-chargers .row").count();
  ok(some > 0 && some < all, `with a price only: ${some} of ${all}`);
  ok(await page.locator("#list-chargers .row .p:empty").count() === 0, "every listed one has a price");
  await filters(page, '[data-only="all"]');
  ok(await page.locator("#list-chargers .row").count() === all, "all again");
  await own.click();
  await page.locator(".sheet.in #namestation").waitFor(); await wait(500);
  await shot(page, `${scheme}-89-own-sheet`);
  await page.click("#namestation");
  await page.locator(".sheet.in #w_name").waitFor(); await wait(400);
  await page.fill("#w_name", "Hofladen Beispiel");
  await shot(page, `${scheme}-90-name-it`);
  await page.click("#where-save"); await done();
  ok(sentTo("update_entry").station === "Hofladen Beispiel" && sentTo("update_entry").entry_id === "a0f1e2d3c4", "the name is saved on the charge");
  await page.locator('[data-place="owna0f1e2d3c4"]', { hasText: "Hofladen Beispiel" }).waitFor({ timeout: 9000 });
  ok(true, "and the place carries it");

  await page.click('#tabs [data-tab="overview"]');
  await page.waitForSelector(".hero");
  ok(await page.locator("[data-askwhere]").count() === 0, "not asked again");
  await page.locator('[data-open="a0f1e2d3c4"]').first().click();
  await page.locator(".sheet.in .kv").waitFor(); await wait(500);
  text = (await page.locator(".sheet .kv").innerText()).replace(/\s+/g, " ");
  ok(text.includes("Nessuna tessera") && text.includes("con ADAC e-Charge avresti pagato 7,50 €") && text.includes("+2,90 €"), `what the card would have cost: ${text}`);
  await shot(page, `${scheme}-91-compare`);
  await page.click("#edit");
  await page.locator(".sheet.in #f_card").waitFor(); await wait(300);
  ok(await page.inputValue("#f_card") === "" && (await page.locator("#f_card option").first().innerText()).includes("Nessuna tessera (app/carta alla colonnina)"), "a recognised charge has no card until chosen");
  await page.selectOption("#f_card", "c1");
  ok(await page.inputValue("#f_total") === "4.6", `what was paid stays ${await page.inputValue("#f_total")}`);
  await page.click("#save"); await done();
  ok(sentTo("update_entry").total_cost === 4.6 && sentTo("update_entry").card === "c1", `and is sent: ${JSON.stringify(sentTo("update_entry"))}`);

  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.locator("#cards").scrollIntoViewIfNeeded();
  await page.locator('#cards [data-cardon="c1"]').click();
  await page.locator("#cards .cardrow.off").waitFor({ timeout: 8000 });
  ok(sentTo("set_charge_card").active === false && !(await page.isChecked('#cards [data-cardon="c1"]')), "switched off");
  await wait(600); await shot(page, `${scheme}-92-card-off`);
  await page.click("#fab"); await page.click('.sheet [data-kind="charge"]');
  await page.locator(".sheet.in #f_qty").waitFor();
  ok(await page.locator("#f_card").count() === 0, "a card switched off is not offered");
  await page.keyboard.press("Escape"); await done();
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#list-chargers .row").first().waitFor({ state: "attached" });
  await settle(page, 900);
  ok(!(await page.locator("#list-chargers").innerText()).includes("ADAC"), "nor on the map");
  await page.click('#tabs [data-tab="overview"]'); await wait(300); // on the map there is no gear: Spese first
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.locator('#cards [data-cardon="c1"]').click();
  await page.locator("#cards .cardrow:not(.off)").waitFor({ timeout: 8000 });
  ok(sentTo("set_charge_card").active === true, "and on again");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
fake.reset();

// --------------------------------------------- 0.5.0b4: looking for a place on the map
for (const scheme of ["light", "dark"]) {
  console.log(`== a place searched for, ${scheme} ==`);
  fake.reset();
  const { context, page, errors } = await newPage(scheme);
  await openApp(page);
  const searches = () => fake.calls.filter((c) => c.action === "search");
  const lastMap = () => fake.calls.findLast((c) => c.action === "map").query;
  const before = searches().length;
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#list-chargers .row").first().waitFor({ state: "attached" });
  await page.click("#place_q");
  await wait(900);
  ok(searches().length === before, "opening the map and the box asks nothing");
  await page.locator("#place_q").pressSequentially("borgo", { delay: 90 });
  await page.locator('[data-pick="found:0"]').waitFor({ timeout: 8000 });
  await wait(900);
  let asked = searches().slice(before);
  ok(asked.length === 1 && asked[0].body.q === "borgo" && Object.keys(asked[0].body).join() === "q", `one request, after the last letter: ${JSON.stringify(asked.map((c) => c.body))}`);
  const panel = await page.locator("#placelist").innerText();
  ok(panel.includes("Borgo Esempio") && panel.includes("Regione Prova") && panel.includes("Photon") && panel.includes("OpenStreetMap"), "suggestions, with their source");
  await settle(page, 600);
  await shot(page, `${scheme}-93-suggestions`);
  await page.click('[data-pick="found:0"]');
  await page.locator("#destline", { hasText: "Borgo Esempio" }).waitFor({ timeout: 8000 });
  await page.locator(".mapbox:not(.mini) .pin.dest", { hasText: "Destinazione" }).waitFor();
  ok(/center=place&lat=44\.9&lon=8\.9/.test(lastMap()), `the map is asked around the place: ${lastMap()}`);
  ok(await page.locator('[data-center="place"].on').count() === 1 && !(await page.locator("#placelist").isVisible()), "the destination chip is on, the suggestions closed");
  ok((await page.locator("#dest-go").getAttribute("href")).includes("44.9,8.9"), "take me there, to the destination");
  await settle(page, 900);
  await shot(page, `${scheme}-94-destination`);
  await filters(page, '[data-rad="5"]'); await wait(500);
  ok(lastMap().includes("radius=5") && lastMap().includes("center=place"), "a radius keeps the destination");
  await page.click('[data-center="home"]'); await wait(500);
  ok(lastMap().includes("center=home") && await page.locator("#destline").isHidden(), "home");
  await page.click('[data-center="place"]'); await wait(500);
  ok(lastMap().includes("center=place"), "and back to the destination");
  await pullList(page);
  await page.locator("#list-chargers .row").first().click();
  await page.locator(".sheet.in #keepplace").waitFor();
  ok(await page.locator(".sheet #nav-google").count() === 1 && await page.locator(".sheet #nav-apple").count() === 1, "navigation from a charger");
  await page.click("#keepplace");
  ok((await page.locator("#keepplace").innerText()).includes("Togli dalle preferite"), "saved as a favourite");
  await wait(400); await shot(page, `${scheme}-95-favourite`);
  await page.keyboard.press("Escape");
  await page.waitForSelector(".sheet", { state: "detached" });
  ok((await page.locator("#list-chargers .row").first().innerText()).includes("⭐"), "with its star in the list");
  await pullList(page, "closed");
  await page.click("#place_q");
  let listed = await page.locator("#placelist").innerText();
  ok(/preferite/i.test(listed) && /recenti/i.test(listed) && listed.includes("Borgo Esempio"), `favourites and recent: ${listed.replace(/\n/g, " ")}`);
  await settle(page, 500); await shot(page, `${scheme}-96-recent`);
  await page.click('[data-drop="recent:0"]');
  listed = await page.locator("#placelist").innerText();
  ok(!/recenti/i.test(listed) && /preferite/i.test(listed), "a recent one can be removed");
  asked = searches().length;
  await page.fill("#place_q", "rotto"); await page.getByText("non risponde").waitFor({ timeout: 8000 });
  await page.fill("#place_q", "nulla"); await page.getByText("Nessun luogo trovato").waitFor({ timeout: 8000 });
  await page.fill("#place_q", "bo"); await wait(900);
  ok(searches().length === asked + 2, "two letters are not searched for");
  await page.keyboard.press("Escape");
  await page.reload(); await page.waitForSelector("#tabs");
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#list-chargers .row").first().waitFor({ state: "attached" });
  ok(lastMap().includes("center=car") && await page.locator("#destline").isHidden(), "opened again: around the car");
  await page.click('[data-center="place"]');
  ok(await page.evaluate(() => document.activeElement?.id) === "place_q" && /preferite/i.test(await page.locator("#placelist").innerText()), "no destination yet: the box, with the favourites");
  await page.click('[data-pick="saved:0"]');
  await page.locator("#destline").waitFor({ timeout: 8000 });
  ok(lastMap().includes("center=place"), "a favourite is a destination");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
for (const scheme of ["light", "dark"]) {
  console.log(`== a place searched for on a PC, ${scheme} ==`);
  fake.reset();
  const context = await browser.newContext({ viewport: { width: 1366, height: 850 }, colorScheme: scheme, locale: "it-IT" });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await openApp(page);
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#list-chargers .row").first().waitFor({ state: "attached" });
  await page.fill("#place_q", "borgo");
  await page.locator('[data-pick="found:0"]').waitFor({ timeout: 8000 });
  await settle(page, 600);
  const top = await page.locator('[data-pick="found:1"]').evaluate((b) => { const r = b.getBoundingClientRect(); return b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); });
  ok(top, "the suggestions lie over the map");
  await shot(page, `${scheme}-97-pc-suggestions`);
  await page.press("#place_q", "Enter");
  await page.locator("#destline").waitFor({ timeout: 8000 });
  await settle(page, 900);
  await page.locator("#list-chargers .row").first().click();
  await page.locator(".leaflet-popup .pop [data-go]").waitFor();
  ok((await page.locator(".pop [data-go]").innerText()).includes("Portami qui") && /google\.com\/maps\/dir.*destination=44\./.test(await page.locator(".pop [data-go]").getAttribute("href")), "take me there, from the bubble");
  await page.click(".pop [data-keep]");
  ok((await page.locator(".pop [data-keep]").innerText()).includes("Togli") && (await page.locator("#list-chargers .row.sel").innerText()).includes("⭐"), "saved from the bubble");
  await settle(page, 600);
  await shot(page, `${scheme}-98-pc-destination`);
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
fake.reset();

// --------------------------------------------- 0.5.0b5: the map's controls on a phone
for (const [width, height] of [[390, 844], [375, 667]]) for (const scheme of ["light", "dark"]) {
  const tag = `${width}x${height} ${scheme}`;
  console.log(`\n== the map on a phone, ${tag} ==`);
  fake.reset();
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await openApp(page);
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#listpeek .row").waitFor();
  await page.locator(".mapbox img.leaflet-tile-loaded").first().waitFor({ timeout: 8000 });
  await settle(page, 900);
  const name = `${width}-${scheme}`;
  await shot(page, `${name}-100-map`);

  const outside = () => page.evaluate(() => [...document.querySelectorAll("#mapview button, #mapview input, #mapview a, #tabs button")]
    .filter((el) => !el.closest(".leaflet-container") && el.checkVisibility() && !el.closest("#maplist"))
    .map((el) => ({ el, r: el.getBoundingClientRect() }))
    .filter(({ r }) => r.left < -0.5 || r.top < -0.5 || r.right > innerWidth + 0.5 || r.bottom > innerHeight + 0.5)
    .map(({ el, r }) => `${el.outerHTML.slice(0, 60)} ${Math.round(r.right)}x${Math.round(r.bottom)}`));
  let out = await outside();
  ok(out.length === 0, `no control off the screen ${out.join(" | ")}`);
  ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight + 1), "the page does not scroll");
  const m = await page.evaluate(() => {
    const r = (s) => document.querySelector(s).getBoundingClientRect();
    const credit = document.querySelector("#mapview .leaflet-control-attribution"), c = credit.getBoundingClientRect();
    const nav = r("#tabs"), fab = r("#fab"), box = r("#mapview .mapbox");
    return { map: box.height / innerHeight, under: box.bottom <= Math.min(nav.top, fab.top) + 0.5, credit: c.bottom <= r(".mapside").top + 0.5 && c.top >= box.top && credit.contains(document.elementFromPoint(c.left + c.width / 2, c.top + 4)),
      pills: r(".pills").height, text: document.querySelector(".pills").innerText.replace(/\n/g, " · "), fits: document.querySelector(".pills").scrollWidth - document.querySelector(".pills").clientWidth, header: document.querySelector(".v-map header.top").checkVisibility(), chips: document.querySelectorAll("#mapview .chips").length, peek: document.querySelectorAll("#listpeek .row").length, list: document.querySelector("#maplist").checkVisibility() };
  });
  ok(m.map >= 0.7, `the map has ${Math.round(m.map * 100)}% of the height`);
  ok(m.under, "the bar at the bottom covers none of the map");
  ok(m.credit, "the attribution is visible above the list's sheet");
  ok(!m.header && m.chips === 0 && m.pills >= 44, `one row with the search, one line of summary: ${m.text} (${m.fits} px more to the side)`);
  ok(m.peek === 1 && !m.list, "closed: only the cheapest, in one row");
  const small = await page.evaluate(() => [...document.querySelectorAll("#mapsearch button:not([hidden]), #mapsearch input, .pills, #centres button, .fsbtn, .grip, #listpeek .row")]
    .filter((el) => el.checkVisibility()).map((el) => [el.getBoundingClientRect(), el]).filter(([r]) => r.height < 43.5 || r.width < 39.5).map(([r, el]) => `${el.className || el.tagName} ${Math.round(r.width)}x${Math.round(r.height)}`));
  ok(small.length === 0, `everything to tap is big enough ${small.join(" | ")}`);
  const overlap = () => page.evaluate(() => {
    const pins = [...document.querySelectorAll(".mapbox:not(.mini) .pin:not(.car):not(.home):not(.dest)")].map((p) => [p.innerText.replace(/\n/g, " "), p.getBoundingClientRect()]);
    const bad = [];
    pins.forEach(([a, r], i) => pins.slice(i + 1).forEach(([b, s]) => { if (r.left < s.right - 1 && s.left < r.right - 1 && r.top < s.bottom - 1 && s.top < r.bottom - 1) bad.push(`${a} / ${b}`); }));
    return { bad, clusters: [...document.querySelectorAll(".mapbox:not(.mini) .pin.cluster")].map((p) => p.innerText.replace(/\s+/g, " ")), n: pins.length };
  });
  let pins = await overlap();
  const onCar = () => page.evaluate(() => {
    const own = [...document.querySelectorAll(".mapbox:not(.mini) .pin.car, .mapbox:not(.mini) .pin.car .at, .mapbox:not(.mini) .pin.home, .mapbox:not(.mini) .pin.dest")].map((p) => p.getBoundingClientRect());
    return [...document.querySelectorAll(".mapbox:not(.mini) .pin:not(.car):not(.home):not(.dest)")].filter((p) => { const r = p.getBoundingClientRect(); return own.some((s) => r.left < s.right - 1 && s.left < r.right - 1 && r.top < s.bottom - 1 && s.top < r.bottom - 1); }).map((p) => p.innerText);
  });
  ok((await onCar()).length === 0, `no price lies on the car or home ${(await onCar()).join(" | ")}`);
  ok(pins.bad.length === 0 && pins.clusters.some((c) => /^\d+( 💶)? · da \d,\d\d €$/.test(c)), `no label covers another; groups say from which price: ${pins.clusters.join(", ")} ${pins.bad.join(" | ")}`);

  // the filters
  const query = () => fake.calls.findLast((c) => c.action === "map").query;
  await page.click("#mapsearch [data-filters]");
  await page.locator(".sheet.in.filtersheet").waitFor(); await wait(600);
  await shot(page, `${name}-101-filters`);
  const sheetBad = await page.evaluate(() => [...document.querySelectorAll(".filtersheet .fseg button, .filtersheet .fbtns button")].map((b) => [b, b.getBoundingClientRect()])
    .filter(([b, r]) => r.height < 43.5 || r.left < 0 || r.right > innerWidth + 0.5 || parseFloat(getComputedStyle(b).fontSize) < 15 || b.scrollWidth > b.clientWidth + 1).map(([b]) => b.innerText));
  ok(sheetBad.length === 0, `its buttons are full size and nothing is cut ${sheetBad.join(" | ")}`);
  const applyShown = () => page.locator("#f-apply").evaluate((b) => { const r = b.getBoundingClientRect(); return r.bottom <= innerHeight && b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); });
  ok(await applyShown(), "Apply is on the screen");
  const whole = await page.evaluate(() => { const top = document.querySelector(".filtersheet .fbtns").getBoundingClientRect().top; return [...document.querySelectorAll(".filtersheet .fseg button")].filter((b) => b.getBoundingClientRect().bottom > top + 1).map((b) => b.innerText); });
  ok(whole.length === 0, `every filter on one screen ${whole.join(" | ")}`);
  await page.click('.sheet [data-rad="25"]');
  await page.click(".sheet .x"); await page.waitForSelector(".sheet", { state: "detached" });
  ok(query().includes("radius=10"), "closed without Apply: nothing changed");
  await page.click(".pills");
  await page.locator(".sheet.in.filtersheet").waitFor(); await wait(400);
  await page.click('.sheet [data-rad="25"]'); await page.click('.sheet [data-only="free"]'); await page.click('.sheet [data-order="km"]');
  await page.click('.sheet [data-show="fuel"]');
  ok(await page.locator(".sheet #f-fuel").count() === 0, "no fuel to choose without petrol stations");
  await page.click("#f-apply"); await page.waitForSelector(".sheet", { state: "detached" }); await wait(900);
  let said = (await page.locator(".pills").innerText()).replace(/\n/g, " · ");
  ok(query().includes("radius=25") && said.includes("25 km") && said.includes("distanza") && said.includes("Solo libere") && !said.includes("⛽"), `applied: ${said}`);
  ok((await page.locator(".fbtn b").innerText()) === "4", "the button counts them");
  pins = await overlap();
  ok(pins.bad.length === 0, `at 25 km no label covers another ${pins.bad.join(" | ")}`);
  await page.reload(); await page.waitForSelector("#tabs");
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#listpeek .row").waitFor(); await wait(500);
  said = (await page.locator(".pills").innerText()).replace(/\n/g, " · ");
  ok(said.includes("25 km") && said.includes("Solo libere") && query().includes("radius=25"), `kept on the phone: ${said}`);
  await page.click(".pills"); await page.locator(".sheet.in.filtersheet").waitFor(); await wait(400);
  await page.click("#f-reset"); await page.click("#f-apply");
  await page.waitForSelector(".sheet", { state: "detached" }); await wait(900);
  ok(query().includes("radius=10") && !(await page.locator(".fbtn b").isVisible()), "reset");

  // the list: pulled up, and down
  const side = () => page.evaluate(() => ({ state: document.querySelector(".mapside").dataset.state, h: document.querySelector(".mapside").offsetHeight, room: document.querySelector(".mapwrap").clientHeight,
    rows: [...document.querySelectorAll("#maplist .row")].filter((r) => { const a = r.getBoundingClientRect(), l = document.querySelector("#maplist").getBoundingClientRect(); return r.checkVisibility() && a.top >= l.top - 1 && a.bottom <= l.bottom + 1; }).length }));
  const pull = async (dy) => {
    const r = await page.locator(".grip").boundingBox(), x = r.x + r.width / 2, y = r.y + 14;
    await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x, y + dy, { steps: 12 }); await page.mouse.up(); await wait(500);
  };
  const closed = await side();
  await pull(-150);
  let now = await side();
  ok(now.state === "half" && now.h > closed.h + 150 && now.rows >= 3, `pulled up: half, ${now.rows} rows (${now.h} of ${now.room} px)`);
  await shot(page, `${name}-102-half`);
  const credit = await page.evaluate(() => document.querySelector("#mapview .leaflet-control-attribution").getBoundingClientRect().bottom <= document.querySelector(".mapside").getBoundingClientRect().top + 0.5);
  ok(credit, "the attribution moves up with it");
  await pull(-200);
  now = await side();
  ok(now.state === "open" && Math.abs(now.h - now.room) <= 1, `pulled further: open (${now.rows} rows, ${now.state} ${now.h} of ${now.room})`);
  await shot(page, `${name}-103-open`);
  await pull(500);
  now = await side();
  ok(now.state === "closed" && now.h === closed.h, `pulled down: closed ${now.state} ${now.h}`);
  // with a finger, as on the phone
  const finger = await context.newCDPSession(page);
  const swipe = async (dy) => {
    const r = await page.locator(".grip").boundingBox(), x = r.x + r.width / 2, y = r.y + 20;
    await finger.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
    for (let i = 1; i <= 10; i++) await finger.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: y + (dy * i) / 10 }] });
    await finger.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    await wait(500);
  };
  await swipe(-130);
  ok((await side()).state === "half" && await page.locator("#ptr.spin").count() === 0, `swiped up with a finger: ${(await side()).state}`);
  await swipe(250);
  ok((await side()).state === "closed", `and down again: ${(await side()).state}`);
  await page.click(".grip"); await wait(450);
  ok((await side()).state === "half", "a tap on the handle opens it too");
  await page.locator("#list-chargers .row").first().click();
  await page.locator(".sheet.in .kv").waitFor();
  await page.keyboard.press("Escape"); await page.waitForSelector(".sheet", { state: "detached" });
  await page.click(".grip"); await wait(450); await page.click(".grip"); await wait(450);
  await page.click("#listpeek .row");
  await page.locator(".sheet.in .kv").waitFor();
  ok(true, "the cheapest in the closed sheet opens its details");
  await page.keyboard.press("Escape"); await page.waitForSelector(".sheet", { state: "detached" });

  // around: car, home, a place
  await page.click('#centres [data-center="home"]'); await wait(700);
  ok(query().includes("center=home") && await page.locator('#centres [data-center="home"].on').count() === 1, "home, from its round button");
  await page.click('#centres [data-center="place"]');
  await page.locator("#place_q").pressSequentially("borgo", { delay: 40 });
  await page.locator('[data-pick="found:0"]').click();
  await page.locator("#destline", { hasText: "Borgo Esempio" }).waitFor({ timeout: 8000 });
  await settle(page, 900);
  out = await outside();
  const clear = await page.evaluate(() => { const a = document.querySelector("#destline").getBoundingClientRect(); return [".fsbtn", "#centres"].every((s) => { const b = document.querySelector(s).getBoundingClientRect(); return a.right <= b.left || a.top >= b.bottom || a.bottom <= b.top; }); });
  ok(out.length === 0 && clear && (await page.evaluate(() => document.querySelector("#mapview .mapbox").getBoundingClientRect().height / innerHeight)) >= 0.7, `a destination takes no room from the map ${out.join(" | ")}`);
  await shot(page, `${name}-104-destination`);
  await page.click(".fsbtn"); await wait(400);
  ok(await page.locator("#mapslot.full").count() === 1 && (await page.locator(".mapbox").first().evaluate((b) => b.getBoundingClientRect().height >= innerHeight - 2)), "full screen");
  await page.click(".fsbtn"); await wait(300);
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
for (const scheme of ["light", "dark"]) {
  console.log(`\n== the filters on a PC, ${scheme} ==`);
  fake.reset();
  const context = await browser.newContext({ viewport: { width: 1366, height: 850 }, colorScheme: scheme, locale: "it-IT" });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await openApp(page);
  await page.click('#tabs [data-tab="map"]');
  await page.locator("#list-chargers .row").first().waitFor();
  await settle(page, 900);
  ok(await page.locator("#mapview .chips").count() === 0 && await page.locator(".grip").isVisible() === false && await page.locator("#listpeek").isVisible() === false, "one bar, no rows of chips, the list in its column");
  const box = await page.locator(".mapbox").boundingBox(), side = await page.locator(".mapside").boundingBox();
  ok(box.height > 850 * 0.65 && Math.abs(side.width - 380) < 2 && side.x > box.x + box.width, `map ${Math.round(box.height)} px, list beside it`);
  await shot(page, `${scheme}-105-pc`);
  await page.click(".pills"); await page.locator(".sheet.in.filtersheet").waitFor(); await wait(500);
  await shot(page, `${scheme}-106-pc-filters`);
  await page.keyboard.press("Escape"); await page.waitForSelector(".sheet", { state: "detached" });
  await page.setViewportSize({ width: 390, height: 844 }); await wait(700);
  ok(await page.locator("#listpeek .row").isVisible(), "made narrow: the phone's layout");
  await page.setViewportSize({ width: 1366, height: 850 }); await wait(700);
  ok(await page.locator("#list-chargers .row").first().isVisible() && await page.evaluate(() => !document.querySelector(".mapside").style.height), "and back");
  ok(errors.length === 0, `no errors ${errors.join(" | ")}`);
  await context.close();
}
fake.reset();

// ------------------------------------------------------------------ 0.5.0b6: recognised charges
for (const scheme of ["light", "dark"]) {
  console.log(`\n== recognised charges, ${scheme} ==`);
  fake.reset(); fake.addUnpriced();
  const { context, page, errors } = await newPage(scheme);
  await openApp(page); await settle(page, 600);
  const banner = await page.locator(".banner").first().innerText();
  ok(banner.includes("2,4 kWh") && banner.includes("prezzo non noto"), `a charge without a price says so (${banner.replace(/\n/g, " ")})`);
  await page.click('[data-tab="log"]'); await wait(500);
  ok((await page.locator(".waitbadge").first().innerText()) === "da confermare", "the log marks it in yellow");
  const bar = await page.locator(".waitbar .btn").evaluateAll((all) => all.map((b) => ({ text: b.textContent, h: b.getBoundingClientRect().height, right: b.getBoundingClientRect().right })));
  ok(bar.map((b) => b.text).join() === "Conferma,Modifica,Elimina" && bar.every((b) => b.h >= 44 && b.right <= 390), `with Confirm, Edit and Delete under it (${bar.map((b) => b.text).join()})`);
  await shot(page, `${scheme}-120-log-waiting`);
  await page.click('.waitbar [data-act="confirm"]');
  await page.locator(".sheet.in #f_total").waitFor();
  ok(await page.inputValue("#f_total") === "", "confirming one without a cost asks for the amount");
  await page.click("#save"); await wait(300);
  ok(!fake.calls.some((c) => c.service === "update_entry"), "not saved without it");
  await page.fill("#f_total", "1,18"); await page.click("#save"); await closed(page); await wait(400);
  const done = fake.calls.findLast((c) => c.service === "update_entry").data;
  ok(done.entry_id === "b6b6b6b6b6b6" && done.total_cost === 1.18 && await page.locator(".waitbadge").count() === 0, "with it, it is confirmed");

  // the receipt of that very charge: one entry, if I say so
  for (const [answer, name] of [["1", "yes"], ["0", "no"]]) {
    fake.reset(); fake.addUnpriced();
    await page.reload(); await page.waitForSelector(".hero"); await settle(page, 500);
    await page.click("#fab"); await page.click('.sheet.in [data-kind="charge"]'); await page.locator("#f_qty").waitFor(); await wait(300);
    await page.fill("#f_qty", "9,5"); await page.fill("#f_total", "4,66"); await page.fill("#f_station", "Hofladen Erfunden");
    await page.click("#save");
    await page.locator(".dialog.in").waitFor();
    const asked = await page.locator(".dialog.in h3").innerText();
    if (name === "yes") { ok(/^Aggiorno la ricarica rilevata alle \d\d:\d\d\?$/.test(asked), `asked (${asked})`); await shot(page, `${scheme}-121-replace`); }
    await page.click(`.dialog.in [data-r="${answer}"]`); await closed(page); await wait(500);
    const sent = fake.calls.findLast((c) => c.service === "add_charge").data;
    if (name === "yes") ok(sent.replace === "b6b6b6b6b6b6" && !sent.separate && await page.locator(".banner").count() === 0, "yes: the recognised one becomes it");
    else ok(!sent.replace && sent.separate === true, "no: it stays another one");
  }

  // saved twice already: asked, nothing removed by itself
  fake.reset(); fake.addDouble();
  await page.reload(); await page.waitForSelector(".note.double"); await settle(page, 500);
  const twice = await page.locator(".note.double").innerText();
  ok(/Possibile ricarica doppia il \d\d\/\d\d/.test(twice) && twice.includes("Unisci") && twice.includes("Tieni entrambe"), `a possible double is shown (${twice.split("\n")[0]})`);
  await shot(page, `${scheme}-122-double`);
  await page.click('.note.double [data-settle="1"]'); await wait(900);
  const settled = fake.calls.findLast((c) => c.service === "settle_double").data;
  ok(settled.entry_id === "b6b6b6b6b6b6" && settled.other_id === "b6000000000a" && settled.merge === true && await page.locator(".note.double").count() === 0, "Merge: one entry");

  // a PDF receipt goes up as it is; its time and charge point are saved with the entry
  fake.reset();
  fake.station.aiResult = { kind: "charge", kwh: 9.5, total_cost: 4.66, date: new Date().toISOString().slice(0, 10), station: "Hofladen Erfunden", image: null, complete: true, time_start: "16:10", time_end: "17:05", evse_id: "DE*XYZ*E000123CS0001*01" };
  await page.reload(); await page.waitForSelector(".hero"); await settle(page, 500);
  await page.click("#fab");
  const pdf = path.join(OUT, "_receipt.pdf");
  fs.writeFileSync(pdf, "%PDF-1.4 invented");
  ok((await page.getAttribute("#scanpdf", "accept")) === "application/pdf", "a PDF is chosen with its own button (0.5 rc 2)");
  await page.setInputFiles("#scanpdf", pdf);
  await page.locator("#f_qty").waitFor({ timeout: 10000 }); await wait(500);
  await page.click("#save"); await closed(page); await wait(500);
  const saved = fake.calls.findLast((c) => c.service === "add_charge").data;
  ok(saved.time_start === "16:10" && saved.time_end === "17:05" && saved.evse_id === "DE*XYZ*E000123CS0001*01" && !saved.image, "its time and charge point go with the entry, no file");
  const bad = errors.filter((e) => !/Failed to load resource/.test(e));
  ok(bad.length === 0, `recognised charges ${scheme}: no console errors${bad.length ? " " + bad.join(" | ") : ""}`);
  await context.close();
}

// ------------------------------------------------------------- 0.5.0b7: QR of charging stations
await qrChecks({ browser, fake, ok, OUT });
await pointChecks({ browser, fake, ok, OUT });
await qrPhotoChecks({ browser, fake, ok, OUT });
await compareChecks({ browser, fake, ok, OUT });
await rc1Checks({ browser, fake, ok, OUT });
await rc2Checks({ browser, fake, ok, OUT });
await rc3Checks({ browser, fake, ok, OUT });
await kmB2Checks({ browser, fake, ok, OUT });
await alertsB2Checks({ browser, fake, ok, OUT });
await settingsB4Checks({ browser, fake, ok, OUT });
await mapB5Checks({ browser, fake, ok, OUT });
await prices052Checks({ browser, fake, ok, OUT });
await sources053Checks({ browser, fake, ok, OUT });
await keys051Checks({ fake, ok, OUT });
await carLink051Checks({ browser, fake, ok, OUT });
await rc4Checks({ browser, fake, ok, OUT });
await rc5Checks({ browser, fake, ok, OUT });
await rc6Checks({ browser, fake, ok, OUT });
await rc2QrChecks({ browser, fake, ok, OUT });
await pointPopupCheck({ browser, fake, ok, OUT });
await review054Checks({ browser, fake, ok, OUT });
await homePlacesChecks({ browser, fake, ok, OUT });
await chargeIconChecks({ browser, fake, ok, OUT });

await browser.close();
await fake.close();
console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
process.exit(failures ? 1 : 0);
