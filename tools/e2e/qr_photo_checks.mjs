// 0.5.0b9: "Scegli foto del QR" reads a real phone photo, in the browser against the fake Home Assistant.
// Run by run.mjs, or alone: node qr_photo_checks.mjs
//
// The photos are made here, in the page, with the app's own qrcode.js: 4032×3024 like a 12 MP phone,
// the station's sticker small in it (8 % and 15 % of the width), blurred, one of them stored on its
// side with the EXIF "turn 90°" (as an iPhone does). No real photo, made-up link. Plus a picture this
// browser cannot open (HEIC bytes) and one without a QR: each says its own thing and offers "Incolla
// il link". No BarcodeDetector (like an iPhone), so the bundled jsQR reads them.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import { savedHas } from "./saved_screen.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";
import { fakeCamera } from "./qr_checks.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const LINK = "https://laden.m8mit.de/start/DE*XYZ*E0001234*01";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** In the page: a 4032×3024 photo with the QR `frac` of its width, blurred; JPEG bytes in base64. */
export async function makePhoto({ text, frac, blur, sideways }) {
  const { default: qrcode } = await import("/car_costs_static/app/vendor/qrcode.js");
  const W = 4032, H = 3024, c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d");
  const sky = g.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, "#9fb3c2"); sky.addColorStop(1, "#4a5357");
  g.fillStyle = sky; g.fillRect(0, 0, W, H);
  g.fillStyle = "#2f3a40"; g.fillRect(W * 0.3, H * 0.12, W * 0.42, H * 0.9);           // the station
  g.fillStyle = "#d9e021"; g.fillRect(W * 0.3, H * 0.2, W * 0.42, H * 0.05);           // its stripe
  g.fillStyle = "#11181c"; g.fillRect(W * 0.38, H * 0.3, W * 0.26, H * 0.16);          // its screen
  if (text) {
    const q = qrcode(0, "M"); q.addData(text); q.make();
    const n = q.getModuleCount(), side = W * frac, cell = side / n, pad = cell * 4;
    const s = document.createElement("canvas");
    s.width = s.height = Math.ceil(side + 2 * pad);
    const sg = s.getContext("2d");
    sg.fillStyle = "#fbfbf7"; sg.fillRect(0, 0, s.width, s.height);
    sg.fillStyle = "#151515";
    for (let r = 0; r < n; r++) for (let k = 0; k < n; k++) if (q.isDark(r, k)) sg.fillRect(pad + k * cell, pad + r * cell, cell + 0.6, cell + 0.6);
    g.save();
    g.translate(W * 0.51, H * 0.66);
    g.rotate(-0.06);                                     // not quite straight
    g.filter = `blur(${blur}px)`;
    g.drawImage(s, -s.width / 2, -s.height / 2);
    g.restore();
  }
  // grain, like a photo
  const img = g.getImageData(0, 0, W, H), d = img.data;
  let seed = 7;
  for (let i = 0; i < d.length; i += 4) { seed = (seed * 1103515245 + 12345) & 0x7fffffff; const v = (seed % 17) - 8; d[i] += v; d[i + 1] += v; d[i + 2] += v; }
  g.putImageData(img, 0, 0);
  let out = c;
  if (sideways) {   // stored turned left: the EXIF says "turn 90° right" to show it
    out = document.createElement("canvas");
    out.width = H; out.height = W;
    const o = out.getContext("2d");
    o.translate(0, W); o.rotate(-Math.PI / 2); o.drawImage(c, 0, 0);
  }
  const blob = await new Promise((r) => out.toBlob(r, "image/jpeg", 0.88));
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

/** An EXIF block with Orientation = 6 (turn 90° right), put right after the JPEG's start. */
function withExifTurn(jpeg) {
  const tiff = Buffer.from([0x4d, 0x4d, 0x00, 0x2a, 0, 0, 0, 8, 0, 1, 0x01, 0x12, 0, 3, 0, 0, 0, 1, 0, 6, 0, 0, 0, 0, 0, 0]);
  const body = Buffer.concat([Buffer.from("Exif\0\0", "binary"), tiff]);
  const app1 = Buffer.concat([Buffer.from([0xff, 0xe1, (body.length + 2) >> 8, (body.length + 2) & 0xff]), body]);
  return Buffer.concat([jpeg.subarray(0, 2), app1, jpeg.subarray(2)]);
}

// HEIC as an iPhone writes it, as far as the first bytes go: Chromium cannot open it (Safari can).
const HEIC = Buffer.concat([Buffer.from([0, 0, 0, 0x18]), Buffer.from("ftypheic\0\0\0\0mif1heic", "binary"), Buffer.alloc(4000, 0x5a)]);

export async function qrPhotoChecks({ browser, fake, ok, OUT }) {
  console.log("\n== QR from a photo (0.5.0b9) ==");
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const toastHas = (page, text, timeout = 15000) => page.waitForFunction((t) => document.querySelector("#toast.in")?.textContent.includes(t), text, { timeout }).then(() => true, () => false);
  const reports = () => fake.calls.filter((c) => c.service === "report_qr_read").map((c) => c.data);
  const saves = () => fake.calls.filter((c) => c.service === "save_charge_qr");

  fake.reset();
  fake.station.qrStation = true;
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: "light", locale: "it-IT" });
  await context.addInitScript(fakeCamera);
  const page = await context.newPage();
  const errors = [], asked = [];
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(`${m.type()}: ${m.text()}`); });
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("request", (r) => asked.push(r.url()));

  /** The app, parked at the station without a QR, and its camera sheet open. */
  async function scanner() {
    fake.reset();
    fake.station.qrStation = true;
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector("#arrival-scan", { timeout: 15000 });
    await page.click("#arrival-scan");
    await page.waitForSelector(".sheet.in #qr-video");
    await wait(400);
  }
  const photo = async (name, buffer, mimeType) => {
    const at = Date.now();
    await page.setInputFiles(".sheet.in #qr-photo input[type=file]", { name, mimeType, buffer });
    return at;
  };
  const hint = () => page.locator(".sheet.in #qr-hint").innerText();

  await scanner();
  const photos = {};
  for (const [key, o] of Object.entries({ small: { frac: 0.08, blur: 4, sideways: true }, medium: { frac: 0.15, blur: 6, sideways: false }, none: { frac: 0, blur: 0 } })) {
    const b64 = await page.evaluate(makePhoto, { text: o.frac ? LINK : "", ...o });
    photos[key] = o.sideways ? withExifTurn(Buffer.from(b64, "base64")) : Buffer.from(b64, "base64");
  }
  ok(photos.small.length > 500000 && photos.small[2] === 0xff && photos.small[3] === 0xe1, `the photos are made: 4032×3024 JPEG, ${Math.round(photos.small.length / 1024)} kB, EXIF turned`);

  // what 0.5.0b8 did: the whole photo at 800 px, once. It finds nothing in the small one.
  const before = await page.evaluate(async (b64) => {
    const { loadPicture, readStill, decoder } = await import("/car_costs_static/app/qrread.js");
    const bytes = Uint8Array.from(atob(b64), (ch) => ch.charCodeAt(0));
    const pic = await loadPicture(new File([bytes], "IMG_0001.JPG", { type: "image/jpeg" }));
    const got = await readStill(pic.source, pic.width, pic.height, await decoder(), { budget: 0 });
    pic.close();
    return { text: got.text, tries: got.tries, w: pic.width, h: pic.height };
  }, photos.small.toString("base64"));
  ok(before.text === null && before.tries === 1, "the way of 0.5.0b8 (whole photo at 800 px) does not find the small QR");
  ok(before.w === 4032 && before.h === 3024, `the EXIF turn is applied: ${before.w}×${before.h}`);

  // 1. the small sticker (8 %), blurred, on its side: read and saved
  let at = await photo("IMG_0001.JPG", photos.small, "image/jpeg");
  ok((await hint()).includes("Cerco il QR") || saves().length > 0, "while it looks: \"Cerco il QR…\"");
  ok(await savedHas(page, "QR salvato"), "the QR at 8 % of a 12 MP photo, blurred and turned, is read and saved");
  const ms8 = Date.now() - at;
  ok(saves().at(-1)?.data.url === LINK, "the link read is the sticker's");
  let r = reports().at(-1);
  ok(r?.result === "read" && r.source === "photo" && r.width === 4032 && r.height === 3024 && r.tries > 1 && r.type === "image/jpeg", `reported to Home Assistant: read, ${r?.width}×${r?.height}, ${r?.tries} tries, ${r?.ms} ms`);
  ok(ms8 < 8000 && r.ms <= 3600, `within the time limit (${r?.ms} ms reading, ${ms8} ms in all)`);
  ok(!JSON.stringify(r).includes("http"), "the report has no link and no picture");

  // 2. the bigger sticker (15 %)
  await scanner();
  at = await photo("IMG_0002.JPG", photos.medium, "image/jpeg");
  ok(await savedHas(page, "QR salvato"), "the QR at 15 % of the photo is read and saved");
  r = reports().at(-1);
  ok(r?.result === "read", `reported: read in ${r?.tries} tries, ${r?.ms} ms`);

  // 3. a picture this browser cannot open (HEIC here): "not readable", not "no QR"
  await scanner();
  await photo("IMG_0003.HEIC", HEIC, "image/heic");
  await page.waitForFunction(() => document.querySelector(".sheet.in #qr-hint.warn")?.textContent.includes("Non riesco ad aprire"), null, { timeout: 8000 }).catch(() => {});
  ok((await hint()).includes("Non riesco ad aprire questa immagine"), `a picture it cannot open says so (${await hint()})`);
  r = reports().at(-1);
  ok(r?.result === "unreadable" && r.type === "image/heic" && r.size_kb >= 3, `reported: unreadable, ${r?.type}, ${r?.size_kb} kB`);
  ok(await page.locator(".sheet.in #qr-paste-wrap:not([hidden]) #qr-paste").count() === 1, "\"Incolla il link\" is offered");

  // 4. a photo without a QR: "can't find the QR" and "Incolla il link"; a pasted link is checked as before
  await scanner();
  await photo("IMG_0004.JPG", photos.none, "image/jpeg");
  await page.waitForFunction(() => document.querySelector(".sheet.in #qr-hint.warn")?.textContent.includes("Non trovo il QR"), null, { timeout: 10000 }).catch(() => {});
  ok((await hint()) === "Non trovo il QR: avvicina la foto al QR o ritagliala.", `no QR in the photo: a useful message (${await hint()})`);
  r = reports().at(-1);
  ok(r?.result === "no_qr" && r.tries >= 6, `reported: no QR, ${r?.tries} tries, ${r?.ms} ms${r?.time_up ? ", time up" : ""}`);
  console.log(`  note  it gives up after ${r.ms} ms: the budget is 3 s and one try can run past it on a slow machine`);
  await page.click(".sheet.in #qr-paste");
  await page.waitForSelector(".sheet.in #qr-paste-form:not([hidden]) #qr-link");
  await wait(300);
  await shot(page, "light-13p-paste");
  await page.fill(".sheet.in #qr-link", "http://laden.m8mit.de/start/DE*XYZ*E0001234*01");
  const n = saves().length;
  await page.click(".sheet.in #qr-paste-form button[type=submit]");
  ok(await toastHas(page, "https"), "a pasted http link is refused, as a scanned one");
  ok(saves().length === n && await page.locator(".sheet.in #qr-paste-form").count() === 1, "nothing saved, the field stays");
  await page.fill(".sheet.in #qr-link", LINK);
  await page.click(".sheet.in #qr-paste-form button[type=submit]");
  ok(await savedHas(page, "QR salvato"), "a pasted https link is saved like a scanned one");
  ok(saves().at(-1)?.data.url === LINK && saves().at(-1)?.data.confirm === false, "with the same checks (Home Assistant decides)");

  // 5. the camera: a small sticker far away is found after 5 s, trying bigger and in parts
  fake.reset();
  fake.station.qrStation = true;
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector("#arrival-scan", { timeout: 15000 });
  await page.evaluate((t) => { window.__camSize = [1920, 1080]; window.__qrPx = 100; window.__qrText = t; }, LINK);
  const cam = Date.now();
  await page.click("#arrival-scan");
  const quick = await savedHas(page, "QR salvato", 4000);
  ok(!quick, "the far sticker is too small for the quick look at 800 px");
  ok(await savedHas(page, "QR salvato", 12000), `after 5 s the camera looks bigger and in parts: read (${Math.round((Date.now() - cam) / 100) / 10} s)`);
  r = reports().at(-1);
  ok(r?.result === "read" && r.source === "camera", `reported: read by the camera, ${r?.tries} tries`);

  // 6. the reader comes with the app's version, and it is there offline too
  const jsqr = asked.filter((u) => u.includes("/vendor/jsQR.js"));
  ok(jsqr.length > 0 && jsqr.every((u) => /jsQR\.js\?v=\d/.test(u)), `jsQR is asked with the version filled in (${jsqr[0]?.split("/app/")[1]})`);
  ok(asked.some((u) => /qrread\.js\?v=\d/.test(u)), "and so is qrread.js");
  await page.evaluate(() => navigator.serviceWorker.ready);
  await wait(800);
  await context.setOffline(true);
  await page.reload();
  await page.waitForSelector(".hero", { timeout: 10000 });
  const offline = await page.evaluate(async (url) => { try { await import(url); return typeof self.jsQR === "function"; } catch (e) { return String(e); } }, new URL(jsqr[0]).pathname + new URL(jsqr[0]).search);
  ok(offline === true, `offline, the service worker gives the QR reader (${offline})`);
  await context.setOffline(false);

  await context.close();
  ok(errors.filter((e) => !/Failed to load resource|net::ERR/.test(e)).length === 0, "no console errors" + errors.join(" | "));
}

// alone: its own fake Home Assistant and browser
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await qrPhotoChecks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
