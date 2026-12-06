// 0.5.0b7: the QR codes of charging stations, in the browser against the fake Home Assistant.
// Run by run.mjs, or alone: node qr_checks.mjs
//
// The camera is a fake one: a canvas stream showing a QR made with the app's own qrcode.js, and no
// BarcodeDetector (like an iPhone), so the bundled jsQR reads it. Stations, IDs and links are made up.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import { savedHas } from "./saved_screen.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const LINK = "https://laden.m8mit.de/start/DE*XYZ*E0001234*01";
const PLAIN = "http://laden.m8mit.de/start/DE*XYZ*E0001234*01";
const OTHER = "https://laden.allego.example/DE*XYZ*E0001234*01";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** Runs in every page and frame before the app: the camera shows window.__qrText as a QR. */
export function fakeCamera() {
  try { delete window.BarcodeDetector; } catch { /* not there */ }
  window.__cameraOpened = 0;
  if (!navigator.mediaDevices) return;
  navigator.mediaDevices.getUserMedia = async () => {
    window.__cameraOpened++;
    const { default: qrcode } = await import("/car_costs_static/app/vendor/qrcode.js");
    // window.__camSize / __qrPx: a bigger camera with a small, far sticker (0.5.0b9)
    const [W, H] = window.__camSize || [480, 640], side = window.__qrPx || 300;
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    let tick = 0;
    const draw = () => {
      g.fillStyle = "#56656b"; g.fillRect(0, 0, W, H);           // the station around the sticker
      g.fillStyle = tick++ % 2 ? "#57666c" : "#56656b"; g.fillRect(0, 0, 4, 4);   // new frames keep coming
      const text = window.__qrText || "";
      if (!text) return;
      const q = qrcode(0, "M"); q.addData(text); q.make();
      const n = q.getModuleCount(), cell = Math.max(1, Math.floor(side / n)), left = Math.round(W / 2 - (n * cell) / 2), top = Math.round(H / 2 - (n * cell) / 2);
      g.fillStyle = "#fff"; g.fillRect(left - 4 * cell, top - 4 * cell, (n + 8) * cell, (n + 8) * cell);
      g.fillStyle = "#000";
      for (let r = 0; r < n; r++) for (let k = 0; k < n; k++) if (q.isDark(r, k)) g.fillRect(left + k * cell, top + r * cell, cell, cell);
    };
    draw();
    setInterval(draw, 100);
    return c.captureStream(10);
  };
}

export async function qrChecks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const toastHas = (page, text, timeout = 15000) => page.waitForFunction((t) => document.querySelector("#toast.in")?.textContent.includes(t), text, { timeout }).then(() => true, () => false);
  const lastSave = () => fake.calls.filter((c) => c.service === "save_charge_qr").at(-1)?.data;
  const saves = () => fake.calls.filter((c) => c.service === "save_charge_qr").length;

  for (const scheme of ["light", "dark"]) {
    console.log(`\n== QR of charging stations, ${scheme} ==`);
    fake.reset();
    fake.station.qrStation = true;
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    await context.addInitScript(fakeCamera);
    await context.route("https://laden.m8mit.de/**", (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<h1>Pagina dell'operatore</h1>" }));
    const page = await context.newPage();
    const errors = [];
    page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(`${m.type()}: ${m.text()}`); });
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    const S = (n) => `${scheme}-13${n}`;

    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector(".hero");

    // 1. parked at a station without a QR: the banner
    await page.waitForSelector("#arrival-scan", { timeout: 10000 });
    const banner = await page.locator("#arrival").innerText();
    ok(banner.includes("Sei alla colonnina Muster Beispielweg?") && banner.includes("Scansiona il QR per la prossima volta"), `arrival banner (${banner.replace(/\s+/g, " ")})`);
    ok(fake.calls.some((c) => c.action === "arrival"), "the app asked Home Assistant where the car is");
    await wait(400);
    await shot(page, S("0-arrival-banner"));

    // 2. one tap: the camera inside the app, the QR read and saved by itself
    const before = saves();
    await page.click("#arrival-scan");
    await page.waitForSelector(".sheet.in #qr-video");
    await wait(500);   // the sheet has slid in: the camera shows the sticker
    ok(await page.evaluate(() => window.__cameraOpened) >= 1, "one tap opens the camera at once");
    ok(await page.locator(".sheet.in #qr-photo input[type=file]").count() === 1, "\"Scegli foto del QR\" is there too");
    await shot(page, S("1-camera"));   // the camera, before the sticker is in front of it
    await page.evaluate((t) => { window.__qrText = t; }, LINK);
    await page.waitForSelector("#qr-saved.in", { timeout: 15000 }).catch(() => {});
    const screenText = (await page.locator("#qr-saved").innerText().catch(() => "")).replace(/\s+/g, " ");
    const savedToast = await savedHas(page, "QR salvato");
    ok(savedToast, "the QR is read and saved: \"✓ QR salvato\" stays until closed");
    ok(screenText.includes("laden.m8mit.de") && screenText.includes("· 01"), `the screen shows the domain and the charge point (${screenText})`);
    const sent = lastSave();
    ok(saves() === before + 1 && sent?.url === LINK && sent.station_id === "mb0" && sent.confirm === false && sent.evse?.[0] === "DE*XYZ*E0001234", "saved on that station, without asking (known domain, its ID)");
    ok(await page.locator(".sheet.in").count() === 0, "no form: the camera closes by itself");
    await shot(page, S("2-saved"));

    // 3. the banner is now "start charging", with ⚡ Start and pay: it opens the saved link
    await page.waitForSelector("#arrival .btn.pay", { timeout: 10000 });
    const payBanner = await page.locator("#arrival").innerText();
    ok(payBanner.includes("avvia la ricarica") && payBanner.includes("Avvia e paga") && payBanner.includes("laden.m8mit.de"), `banner: start and pay, with the domain (${payBanner.replace(/\s+/g, " ")})`);
    await page.waitForSelector("#toast.in", { state: "detached", timeout: 5000 }).catch(() => {});
    await page.waitForFunction(() => !document.querySelector("#toast.in"), null, { timeout: 5000 }).catch(() => {});
    await wait(300);
    await shot(page, S("3-start-and-pay"));
    const [operator] = await Promise.all([context.waitForEvent("page"), page.click("#arrival .btn.pay")]);
    await operator.waitForLoadState().catch(() => {});
    ok(operator.url() === encodeURI(LINK) || decodeURI(operator.url()) === LINK, `"Avvia e paga" opens the saved link (${operator.url()})`);
    await operator.close();

    // 4. the Car card, parked there: the same button
    await page.click('#tabs [data-tab="car"]');
    await page.waitForSelector("#car-pay .btn.pay", { timeout: 10000 });
    ok(await page.getAttribute("#car-pay .btn.pay", "href") === LINK, "the Car card has \"Avvia e paga\" with the link");
    await page.locator("#card-position").scrollIntoViewIfNeeded();
    await shot(page, S("4-car"));

    // 5. the map: the station's sheet has it too
    await page.click('#tabs [data-tab="map"]');
    await page.locator(".mapside[data-state]").waitFor({ timeout: 15000 });
    for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
    await wait(400);
    await page.click('#mapview [data-place="mb0"]');
    await page.waitForSelector(".sheet.in .btn.pay");
    ok(await page.getAttribute(".sheet.in .btn.pay", "href") === LINK, "the station's sheet on the map has \"Avvia e paga\"");
    await shot(page, S("5-map-sheet"));
    await page.click(".sheet.in [data-close]"); await wait(450);
    if (await page.locator(".arrival-x").count()) await page.click(".arrival-x"); // the arrival banner covers the bar
    await page.click('#tabs [data-tab="overview"]'); await wait(300); // on the map there is no gear: Spese first

    // 6. Settings: the QR saved, with domain, date, Remove / Scan again; and the options
    if (await page.locator(".arrival-x").count()) await page.click(".arrival-x"); // it can come back: the gear is under it
    await page.click('.v-overview header.top [data-tab="settings"].gear'); // from Spese, the gear in the header (never from the map)
    await page.waitForSelector("#qrbox");
    const box = await page.locator("#qrbox").textContent();
    ok(box.includes("QR salvati") && box.includes("laden.m8mit.de") && box.includes("salvato il") && box.includes("Rimuovi") && box.includes("Scansiona di nuovo"), "Settings lists the saved QR with domain, date, Remove / Scan again");
    ok(box.includes("Proponi la scansione del QR all'arrivo") && box.includes("Notifica d'arrivo con Avvia e paga") && await page.inputValue("#qr-radius") === "50"
      && await page.isChecked("#qr-propose") && await page.isChecked("#qr-notify"), "the options, both on, radius 50 m");
    await page.locator("#qrbox").scrollIntoViewIfNeeded();
    await shot(page, S("6-settings"));

    // 7. a link that is not https is refused
    await page.evaluate((t) => { window.__qrText = t; }, PLAIN);
    const count = saves();
    await page.click("#qrbox [data-qr-again]");
    await page.waitForSelector(".sheet.in #qr-video");
    ok(await toastHas(page, "Solo link https"), "http: \"Solo link https: questo QR non viene salvato\"");
    ok(saves() === count, "an http link is never sent to be saved");
    await shot(page, S("7-only-https"));

    // 8. another domain for the same charge point: asked, not replaced by itself
    await page.evaluate((t) => { window.__qrText = t; }, OTHER);
    await page.waitForSelector(".dialog.in", { timeout: 15000 });
    const asked = await page.locator(".dialog.in").innerText();
    ok(asked.includes("QR diverso da quello salvato") && asked.includes("laden.allego.example") && asked.includes("laden.m8mit.de") && asked.includes("adesivo sovrapposto"), `domain changed: asked first (${asked.replace(/\s+/g, " ").slice(0, 160)})`);
    ok(lastSave().confirm === false && fake.calls.filter((c) => c.service === "save_charge_qr").length === count + 1, "the first try only asks Home Assistant, nothing replaced");
    await shot(page, S("8-other-domain"));
    await page.click('.dialog.in [data-r="1"]');
    ok(await savedHas(page, "QR aggiornato –"), "\"Sostituisci\": saved, «QR aggiornato – …» (0.5 rc 2)");
    ok(lastSave().confirm === true && lastSave().url === OTHER, "saved again with the confirmation");
    await page.waitForFunction(() => document.querySelector("#qrbox")?.innerText.includes("laden.allego.example"), null, { timeout: 10000 });
    ok(true, "Settings shows the new domain");

    // 9. options: switched off and saved
    await page.click("#qrbox label.switch:has(#qr-propose)");
    await page.waitForFunction(() => document.querySelector("#qr-propose") && !document.querySelector("#qr-propose").checked, null, { timeout: 10000 });
    const set = fake.calls.filter((c) => c.service === "set_charge_qr_options").at(-1)?.data;
    ok(set?.propose_scan === false, "\"Proponi la scansione\" can be switched off");
    await page.fill("#qr-radius", "80"); await page.press("#qr-radius", "Enter"); await page.locator("#qr-radius").blur(); await wait(600);
    ok(fake.calls.filter((c) => c.service === "set_charge_qr_options").at(-1)?.data.radius_m === 80, "the radius can be changed (80 m)");

    // 10. Remove
    await page.click("#qrbox [data-qr-remove]");
    await page.click('.dialog.in [data-r="1"]');
    await page.waitForFunction(() => !document.querySelector("#qrbox [data-qr-remove]"), null, { timeout: 10000 });
    ok(fake.calls.some((c) => c.service === "remove_charge_qr"), "Remove forgets it");

    const bad = errors.filter((e) => !/Failed to load resource/.test(e));
    ok(bad.length === 0, `QR ${scheme}: no console errors${bad.length ? " " + bad.join(" | ") : ""}`);
    await context.close();
  }

  // the arrival notice, tapped: Home Assistant's panel opens the app with the camera at once
  {
    console.log("\n== QR: from the arrival notice (panel) ==");
    fake.reset();
    fake.station.qrStation = true;
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: "it-IT" });
    await context.addInitScript(fakeCamera);
    const page = await context.newPage();
    await page.goto(`${fake.url}/host?narrow=1&scan=1`);
    const frame = page.frameLocator("iframe");
    await frame.locator(".sheet.in #qr-video").waitFor({ timeout: 20000 });
    ok(true, "?scan=1 (the notice) opens the camera in the app");
    const app = page.frames().find((f) => f.url().includes("/app/index.html"));
    await app.evaluate((t) => { window.__qrText = t; }, LINK);
    const saved = await app.waitForFunction(() => document.querySelector("#qr-saved.in")?.textContent.includes("QR salvato"), null, { timeout: 15000 }).then(() => true, () => false);
    ok(saved && lastSave()?.url === LINK, "read and saved from the panel too");
    await context.close();
  }
}

// alone: its own fake Home Assistant and browser
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await qrChecks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
