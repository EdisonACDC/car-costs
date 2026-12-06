// 0.5.0rc2: the "⋯" of a point with its QR on the map, an operator's page that does not work, and
// a QR that replaced the old one. Then PDF receipts uploaded by hand ("Carica ricevuta PDF"), attached to an entry, already
// registered, completing a charge of the same time, and shared from the mail app (Android). In the
// browser, against the fake Home Assistant. Run by run.mjs, or alone: node rc2_checks.mjs.
// The operator, the charge point, the receipt numbers and the amounts are made up.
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
const closed = (page) => page.waitForSelector(".sheet", { state: "detached", timeout: 10000 });

const EVSE = "DE*ZZZ*E0004242CS0002*01";
const OPERATOR = "Ladepark Erfunden";
/** What the AI reads in the invented PDF: 03.12.2026 16:42–17:30, 13,560 kWh, 6,64 €. */
const READ = { kind: "charge", kwh: 13.56, total_cost: 6.64, price_per_unit: 0.49, date: "2026-12-03", station: OPERATOR, image: "media-source://media_source/local/car_costs/receipt.pdf", complete: true,
  time_start: "16:42", time_end: "17:30", evse_id: EVSE, receipt_no: "ZZ-2026-004242" };

export async function rc2Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  const pdf = path.join(OUT, "_rc2_receipt.pdf");
  fs.writeFileSync(pdf, "%PDF-1.4\n% invented receipt for the checks\n");
  const lastCall = (service) => fake.calls.filter((c) => c.service === service).at(-1)?.data;
  const count = (service) => fake.calls.filter((c) => c.service === service).length;

  for (const scheme of ["light", "dark"]) {
    console.log(`\n== PDF receipts (0.5.0rc2), ${scheme} ==`);
    fake.reset();
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector(".hero");
    await wait(600);
    const S = (n) => `${scheme}-40${n}`;

    // 1. the "+" sheet: two big buttons, the PDF one only for PDFs, and how to do it on an iPhone
    await page.click("#fab");
    await page.waitForSelector(".sheet.in #add-pdf");
    const pdfButton = page.locator(".sheet.in #add-pdf");
    ok(await pdfButton.isVisible(), "«📄 Carica ricevuta PDF» is visible on the + sheet");
    ok(flat(await pdfButton.innerText()).includes("Carica ricevuta PDF"), `its text (${flat(await pdfButton.innerText())})`);
    ok(await page.getAttribute("#scanpdf", "accept") === "application/pdf", "it opens the choice of a file, PDFs only (accept=application/pdf)");
    ok(flat(await page.locator(".sheet.in #add-pdf ~ .choice, .sheet.in label[for=scanfile]").first().innerText()).includes("Foto dello scontrino"), "next to it «📷 Foto dello scontrino»");
    ok(await page.getAttribute("#scanfile", "accept") === "image/*", "the photo button takes photos");
    const help = flat(await page.locator(".sheet.in #pdfhelp").innerText());
    ok(help.includes("Su iPhone: apri l'email → tocca il PDF → Condividi → Salva su File, poi qui scegli il file."), `the line on how to do it on an iPhone (${help})`);
    const box = await pdfButton.boundingBox();
    ok(box && box.height >= 48 && box.width >= 300, `a big button (${Math.round(box?.width)}×${Math.round(box?.height)})`);
    await shot(page, S("1-plus"));

    // 2. the invented PDF: the entry with its time, charge point, kWh, total and receipt number
    fake.station.aiResult = READ;
    await page.setInputFiles("#scanpdf", pdf);
    await page.locator("#f_qty").waitFor({ timeout: 10000 });
    await wait(400);
    const note = flat(await page.locator("#f_pdfread").innerText().catch(() => ""));
    ok(note.includes("Ricevuta PDF letta: il file non viene conservato") && note.includes("ZZ-2026-004242"), `a summary of what was read, not the PDF (${note})`);
    ok(await page.locator(".sheet.in img, .sheet.in iframe, .sheet.in embed, .sheet.in object").count() === 0, "no preview of the PDF");
    ok(await page.inputValue("#f_qty") === "13.56" && await page.inputValue("#f_total") === "6.64" && await page.inputValue("#f_date") === "2026-12-03", "13,560 kWh, 6,64 €, 03.12.2026 in the form");
    await shot(page, S("2-read"));
    await page.click("#save");
    await closed(page); await wait(500);
    const added = lastCall("add_charge");
    ok(added && added.kwh === 13.56 && added.total_cost === 6.64 && added.date === "2026-12-03", `saved: ${JSON.stringify(added && { kwh: added.kwh, total: added.total_cost, date: added.date })}`);
    ok(added?.time_start === "16:42" && added.time_end === "17:30" && added.evse_id === EVSE, "16:42–17:30 at CS0002*01");
    ok(added?.receipt_no === "ZZ-2026-004242" && added.receipt_read === "pdf" && !added.image, "with its receipt number, read from a PDF, no file kept");
    ok(!JSON.stringify(added).match(/card_number|\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b/), "nothing of a payment card is sent");
    const read = fake.calls.filter((c) => c.path?.startsWith("/api/car_costs/receipt/")).at(-1);
    ok(read?.read && read.once, "the PDF is read once");

    // 3. the entry: the receipt in short, no PDF to open
    await page.click('#tabs [data-tab="log"]');
    const row = page.locator(`[data-open]:has-text("${OPERATOR}")`).first();
    await row.waitFor({ timeout: 10000 });
    await row.click();
    await page.waitForSelector(".sheet.in #d_pdfread");
    const detail = flat(await page.locator(".sheet.in").innerText());
    ok(detail.includes("Ricevuta PDF letta: il file non viene conservato") && detail.includes("16:42 – 17:30") && detail.includes(EVSE) && detail.includes("ZZ-2026-004242"), "the entry shows the receipt in short: time, charge point, number");
    ok(await page.locator(".sheet.in .receipt-thumb").count() === 0, "no PDF kept to show");
    await shot(page, S("3-entry"));
    await page.locator(".sheet.in [data-close]").first().click().catch(() => {});
    await closed(page).catch(() => {});

    // 4. the same PDF again: "already registered", nothing new
    const before = count("add_charge");
    await page.click("#fab");
    await page.waitForSelector("#scanpdf", { state: "attached" });
    await page.setInputFiles("#scanpdf", pdf);
    await page.waitForSelector(".sheet.in #dup-title", { timeout: 10000 });
    const dup = flat(await page.locator(".sheet.in").innerText());
    ok(dup.includes("Questa ricevuta è già registrata") && dup.includes(OPERATOR) && dup.includes("16:42"), `«Questa ricevuta è già registrata» with the entry (${dup.slice(0, 120)})`);
    ok(await page.locator("#f_qty").count() === 0 && count("add_charge") === before, "no second entry");
    await shot(page, S("4-dup"));
    await page.click("#dup-open");
    await page.waitForSelector(".sheet.in #d_pdfread");
    ok(true, "«Apri la voce» opens the entry it is");
    await page.locator(".sheet.in [data-close]").first().click().catch(() => {});
    await closed(page).catch(() => {});

    // 5. «📄 Allega PDF» on an entry typed in by hand: its numbers come from the receipt
    fake.addEntry({ id: "rc2m1", kind: "charge", date: "2026-11-28", created: "2026-11-28T10:30:00.000Z", kwh: 18, total_cost: 9, location: "public", station: "Hofladen Erfunden", source: "manual", priced: true, image: null, has_image: false });
    fake.station.aiResult = { ...READ, kwh: 18.21, total_cost: 8.92, date: "2026-11-28", station: "Hofladen Erfunden", time_start: "09:10", time_end: "09:55", evse_id: "DE*ZZZ*E0004243CS0001*02", receipt_no: "ZZ-2026-004300" };
    await page.reload(); await page.waitForSelector(".hero"); await wait(500);
    await page.click('#tabs [data-tab="log"]');
    await page.locator('[data-open="rc2m1"]').click();
    await page.waitForSelector("#d_pdf", { state: "attached" });
    await page.waitForSelector(".sheet.in #pdf-attach", { state: "visible" }).catch(() => {});
    ok(await page.locator(".sheet.in #pdf-attach").isVisible() && flat(await page.locator(".sheet.in #pdf-attach").innerText()).includes("Allega PDF"), "«📄 Allega PDF» next to «📷 Foto»");
    ok(await page.getAttribute("#d_pdf", "accept") === "application/pdf" && (await page.getAttribute("#d_photo", "accept")).includes("application/pdf"), "a PDF also in «Foto»/«Cambia»");
    await page.setInputFiles("#d_pdf", pdf);
    await page.waitForSelector(".sheet.in #f_pdfread", { timeout: 10000 });
    ok(await page.inputValue("#f_qty") === "18.21" && await page.inputValue("#f_total") === "8.92", "the form, filled in with what the PDF says");
    await shot(page, S("5-attach"));
    await page.click("#save");
    await closed(page); await wait(500);
    const upd = lastCall("update_entry");
    ok(upd?.entry_id === "rc2m1" && upd.kwh === 18.21 && upd.total_cost === 8.92 && upd.time_start === "09:10" && upd.receipt_no === "ZZ-2026-004300" && upd.receipt_read === "pdf" && !upd.image, `the entry updated, no file (${JSON.stringify(upd && { id: upd.entry_id, kwh: upd.kwh, total: upd.total_cost, no: upd.receipt_no })})`);

    // 6. from "+", a PDF of a charge already entered at that time: "Aggiorno la ricarica delle 18:05?"
    fake.addEntry({ id: "rc2m2", kind: "charge", date: "2026-11-20", created: "2026-11-20T19:00:00.000Z", kwh: 22, total_cost: 11, location: "public", station: OPERATOR, source: "manual", priced: true, time_start: "18:05", image: null, has_image: false });
    fake.station.aiResult = { ...READ, kwh: 22.4, total_cost: 10.98, date: "2026-11-20", time_start: "18:07", time_end: "18:50", receipt_no: "ZZ-2026-004100" };
    await page.reload(); await page.waitForSelector(".hero"); await wait(500);
    const adds = count("add_charge");
    await page.click("#fab");
    await page.waitForSelector("#scanpdf", { state: "attached" });
    await page.setInputFiles("#scanpdf", pdf);
    await page.locator("#f_qty").waitFor({ timeout: 10000 }); await wait(300);
    await page.click("#save");
    await page.locator(".dialog.in").waitFor();
    const asked = await page.locator(".dialog.in h3").innerText();
    ok(asked === "Aggiorno la ricarica delle 18:05?", `asked (${asked})`);
    await shot(page, S("6-same"));
    await page.click('.dialog.in [data-r="1"]');
    await closed(page); await wait(500);
    const merged = lastCall("update_entry");
    ok(merged?.entry_id === "rc2m2" && merged.kwh === 22.4 && merged.receipt_no === "ZZ-2026-004100" && count("add_charge") === adds, "yes: that charge is completed, no second one");

    // 7. Android: «Condividi → Costi Auto» from the mail app
    const manifest = await (await fetch(`${fake.url}/car_costs_static/app/manifest.webmanifest`)).json();
    const target = manifest.share_target || {};
    ok(target.action === "share-receipt" && target.method === "POST" && target.enctype === "multipart/form-data"
      && target.params?.files?.[0]?.accept?.includes("application/pdf"), `the manifest offers the app to share a PDF to (${JSON.stringify(target)})`);
    const controlled = await page.waitForFunction(() => !!navigator.serviceWorker?.controller, null, { timeout: 15000 }).then(() => true, () => false);
    ok(controlled, "the service worker is there");
    if (controlled) {
      fake.station.aiResult = { ...READ, kwh: 7.5, total_cost: 3.68, date: "2026-11-15", time_start: "12:00", time_end: "12:40", receipt_no: "ZZ-2026-003900" };
      const went = await page.evaluate(async () => {
        const fd = new FormData();
        fd.append("receipt", new File(["%PDF-1.4 shared"], "Ricevuta.pdf", { type: "application/pdf" }));
        const res = await fetch("/car_costs_static/app/share-receipt", { method: "POST", body: fd });
        return { status: res.status, url: res.url, kept: !!(await (await caches.open("car-costs-share")).match("shared-receipt")) };
      });
      ok(went.url.endsWith("index.html?share=1") && went.kept, `the shared PDF waits for the app (${JSON.stringify(went)})`);
      await page.goto(`${fake.url}/car_costs_static/app/index.html?share=1`);
      await page.waitForSelector(".sheet.in #f_pdfread", { timeout: 15000 });
      ok(await page.inputValue("#f_qty") === "7.5", "the app opens the form of the shared receipt");
      const left = await page.evaluate(async () => ({ kept: !!(await (await caches.open("car-costs-share")).match("shared-receipt")), search: location.search }));
      ok(!left.kept && !left.search.includes("share"), `the shared file is not kept, nor ?share (${JSON.stringify(left)})`);
      await shot(page, S("7-shared"));
    }
    ok(errors.length === 0, "no page errors " + errors.join(" | "));
    await context.close();
  }
}

const link = (pillar, n, path = "start") => `https://laden.m8mit.de/${path}/${NAMED_SITE}CS000${pillar}*${n}`;

/** The QR codes at the made-up station: CS0002 · 1 and CS0002 · 2. */
function seedQr(fake) {
  const qr = (id, pillar, n) => ({ id, station: NAMED_STATION.id, name: NAMED_STATION.name, operator: NAMED_STATION.operator, address: NAMED_STATION.address, lat: 51.6211, lon: 10.662,
    evse: `${NAMED_SITE}CS000${pillar}*${n}`, point: String(n), short: `CS000${pillar} · ${n}`, url: link(pillar, n), domain: "laden.m8mit.de", warned: false, saved: "2026-12-01T09:00:00.000Z" });
  fake.addQr(qr("qm1", 2, 1));
  fake.addQr(qr("qm2", 2, 2));
}

export async function rc2QrChecks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== QR of a point on the map (0.5.0rc2), ${scheme} ==`);
    fake.reset();
    fake.station.namedStation = true;
    seedQr(fake);
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
    await context.addInitScript(fakeCamera);
    // the operator's page: never the real one
    await context.route("https://laden.m8mit.de/**", (r) => r.fulfill({ status: 404, contentType: "text/html", body: "<h1>404</h1>" }));
    const page = await context.newPage();
    page.on("popup", (p) => p.close().catch(() => {}));
    const errors = [];
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await page.addInitScript(() => {   // the page goes to the back while the operator's page is open
      window.__hidden = false;
      Object.defineProperty(document, "hidden", { configurable: true, get: () => window.__hidden });
    });
    await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
    await page.waitForSelector(".hero, #install-go");
    if (await page.locator("#install-go").count()) await page.click("#install-go");
    await page.waitForSelector(".hero");
    const S = (n) => `${scheme}-41${n}`;
    const openStation = async () => {
      await page.click('#tabs [data-tab="map"]');
      await page.locator(".mapside[data-state]").waitFor({ timeout: 15000 });
      for (let i = 0; i < 3 && await page.locator(".mapside").getAttribute("data-state") !== "open"; i++) await page.click(".grip");
      await wait(400);
      await page.click(`#mapview [data-place="${NAMED_STATION.id}"]`);
      await page.waitForSelector(".sheet.in .points");
    };
    const rowOf = (code) => page.locator(`.sheet.in .prow:has(.pcode:text-is("${code}"))`);
    await openStation();

    // 1. "⋯" on the points with "QR ✓": "📷 Scansiona di nuovo" and "Rimuovi QR" (0.5 rc 4: "⋯" on
    // every point with its code, for "Cambia tipo presa"; the QR's items only where there is one)
    const mores = await page.$$eval(".sheet.in .prow", (els) => els.map((e) => [e.querySelector(".pcode").textContent.trim(), !!e.querySelector("[data-qr-more]"), e.textContent.includes("QR ✓"), e.querySelector("[data-qr-more]")?.dataset.qrMore || ""]));
    ok(mores.every(([, more, qr, id]) => (qr ? more && !!id : !id)) && mores.filter(([, , , id]) => id).length === 2, `"⋯" with the QR on each point with "QR ✓", on no other (${JSON.stringify(mores)})`);
    await rowOf("CS0002 · 1").locator("[data-qr-more]").click();
    const menu = flat(await rowOf("CS0002 · 1").locator(".pmenu").innerText().catch(() => ""));
    ok(menu.includes("📷 Scansiona di nuovo") && menu.includes("Rimuovi QR"), `the menu: «📷 Scansiona di nuovo», «Rimuovi QR» (${menu})`);
    ok(await rowOf("CS0002 · 1").locator("[data-qr-more]").getAttribute("aria-expanded") === "true", "the menu says it is open");
    await shot(page, S("1-menu"));

    // 2. scanned again, a new QR: "QR aggiornato – CS0002 · 1"
    await page.evaluate((t) => { window.__qrText = t; }, link(2, 1, "s"));
    await rowOf("CS0002 · 1").locator("[data-qr-again-at]").click();
    await page.waitForSelector("#qr-saved.in", { timeout: 15000 });
    const title = flat(await page.locator("#qr-done-title").innerText());
    ok(title === "QR aggiornato – CS0002 · 1", `confirmed: ${title}`);
    const saved = fake.calls.filter((c) => c.service === "save_charge_qr").at(-1)?.data;
    ok(saved?.url === link(2, 1, "s"), "the new link is saved in place of the old one");
    await shot(page, S("2-updated"));
    await page.click("#qr-done-ok");
    await page.waitForSelector(".sheet.in .points");
    await wait(300);

    // 3. "Rimuovi QR" from the map, asked first
    await rowOf("CS0002 · 2").locator("[data-qr-more]").click();
    await rowOf("CS0002 · 2").locator("[data-qr-remove-at]").click();
    await page.locator(".dialog.in").waitFor();
    ok(flat(await page.locator(".dialog.in h3").innerText()) === "Rimuovere questo QR?", "asked first");
    await page.click('.dialog.in [data-r="1"]');
    await page.waitForFunction(() => (document.querySelector(".sheet.in #pt-qr-count")?.textContent || "").includes("1 di 4"), null, { timeout: 15000 }).catch(() => {});
    const removed = fake.calls.filter((c) => c.service === "remove_charge_qr").at(-1)?.data;
    ok(removed?.qr_id === "qm2", "remove_charge_qr for that QR");
    const left = flat(await page.locator(".sheet.in #pt-qr-count").innerText().catch(() => ""));
    ok(left.includes("1 di 4 punti con QR") && await page.locator('.sheet.in [data-qr-more]:not([data-qr-more=""])').count() === 1, `the station shows it at once: ${left}, one QR "⋯" left`);
    await shot(page, S("3-removed"));

    // 4. "Avvia e paga" and the operator's page answers 404: "Il QR è cambiato? 📷 Scansiona di nuovo"
    fake.station.qrGone = true;
    await rowOf("CS0002 · 1").locator("a.btn.pay").click();
    await page.waitForSelector("#qr-broken.in", { timeout: 15000 });
    const broken = flat(await page.locator("#qr-broken").innerText());
    ok(broken.includes("Il QR è cambiato?") && broken.includes("404") && broken.includes("📷 Scansiona di nuovo"), `404: ${broken}`);
    ok(fake.calls.some((c) => c.action === "qr_check" && c.qr === "qm1"), "Home Assistant was asked about the page");
    await shot(page, S("4-gone"));
    await page.click("#qr-broken-ok");
    await page.waitForSelector("#qr-broken", { state: "detached" });

    // 5. back in the app at once: asked too; "📷 Scansiona di nuovo" opens the camera
    fake.station.qrGone = false;
    await page.waitForSelector(".sheet.in .points");
    await rowOf("CS0002 · 1").locator("a.btn.pay").click();
    await page.evaluate(() => { window.__hidden = true; document.dispatchEvent(new Event("visibilitychange")); });
    await wait(1500);
    await page.evaluate(() => { window.__hidden = false; document.dispatchEvent(new Event("visibilitychange")); });
    await page.waitForSelector("#qr-broken.in", { timeout: 5000 }).catch(() => {});
    const back = flat(await page.locator("#qr-broken").innerText().catch(() => ""));
    ok(back.includes("Il QR è cambiato?") && back.includes("Sei tornato subito"), `back at once: ${back}`);
    await page.click("#qr-broken-scan");
    ok(await page.waitForSelector("#qr-video", { timeout: 5000 }).then(() => true, () => false), "«📷 Scansiona di nuovo» opens the camera");
    await page.locator(".sheet.in [data-close]").first().click().catch(() => {});

    // 6. a while at the operator's page: nothing asked
    await page.waitForSelector(".sheet.in .points").catch(() => {});
    if (await rowOf("CS0002 · 1").count()) {
      await page.evaluate(() => { const now = Date.now; window.__realNow = now; });
      await rowOf("CS0002 · 1").locator("a.btn.pay").click();
      await page.evaluate(() => { window.__hidden = true; document.dispatchEvent(new Event("visibilitychange")); Date.now = () => window.__realNow() + 60000; });
      await page.evaluate(() => { window.__hidden = false; document.dispatchEvent(new Event("visibilitychange")); Date.now = window.__realNow; });
      await wait(1200);
      ok(await page.locator("#qr-broken").count() === 0, "back after a minute: nothing asked");
    }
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
  try { await rc2QrChecks({ browser, fake, ok, OUT }); await rc2Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
