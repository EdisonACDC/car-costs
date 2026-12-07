// 0.5.1b4: Settings in parts and the map's keys typed in the app. An index of pills at the top,
// one glass card per part, one open at a time and remembered on the phone; "What each country
// has" inside "Keys and sources", closed. The keys: Paste, Test (200 → valid, 403 → refused),
// Save (the source on at once), Remove; only masked; nothing of it for a user who is not an
// administrator. Also the options' menu of the integration as Home Assistant draws it, from the
// integration's own texts. In the Home Assistant panel of the fake Home Assistant, 390×844, light
// and dark. Run by run.mjs, or alone: node settings_b4_checks.mjs. All the data is made up.
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";
import { overviewFirst } from "./start_page.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();
const GOOD = "e82f0000-demo-0000-0000-000000003097";   // made up
const BAD = "bad0-demo-0000-0000-0000-00000000403";      // made up: the fake refuses it (403)
const ORDER = ["Auto", "Prezzi", "Tessere", "QR colonnine", "Avvisi", "Chiavi e fonti", "Telefoni collegati", "Avanzate"];

async function open(browser, fake, { dark, keep = null }) {
  const context = keep || await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT", colorScheme: dark ? "dark" : "light" });
  if (!keep) await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await page.goto(`${fake.url}/host?dark=${dark ? 1 : 0}&narrow=1&lang=it`);
  let frame = null;
  for (let i = 0; i < 80 && !frame; i++) {
    const found = page.frames().find((f) => f.url().includes("car_costs_static"));
    if (found && (await found.evaluate(() => !!document.querySelector("#tabs")).catch(() => false))) frame = found;
    else await wait(250);
  }
  if (!frame) throw new Error("the app did not open");
  await wait(800);
  await frame.locator('[data-tab="settings"].gear').first().click();
  await frame.locator(".setidx").waitFor({ timeout: 10000 });
  return { context, page, frame, errors };
}

const opened = (frame) => frame.locator(".fold").evaluateAll((els) => els.filter((f) => !f.querySelector(".foldbody").hidden).map((f) => f.dataset.fold));

export async function settingsB4Checks({ browser, fake, ok, OUT }) {
  for (const dark of [false, true]) {
    const scheme = dark ? "dark" : "light";
    console.log(`\n== Settings in parts and keys from the app (0.5.1b4), ${scheme} ==`);
    fake.reset();
    fake.station.realFolds = true;
    fake.station.ocmBad = !dark;   // light: the key in use was refused
    fake.station.keys = { openchargemap: dark ? null : "old0-demo-key-0000-dead", tankerkoenig: null };
    const { context, page, frame, errors } = await open(browser, fake, { dark });

    // 1. the index: eight pills in this order, one card open (the first time: Auto)
    const pills = (await frame.locator(".setidx [data-foldgo]").allTextContents()).map((s) => flat(s).replace(/^\S+\s/, ""));
    ok(pills.join("|") === ORDER.join("|"), `the index: ${pills.join(" · ")}`);
    ok(JSON.stringify(await opened(frame)) === '["auto"]', `only Auto open the first time (${await opened(frame)})`);
    ok(await frame.locator(".fold.glass").count() === 8 && await frame.locator(".foldbody .group.glass").evaluateAll((els) => els.every((e) => getComputedStyle(e).backdropFilter === "none")), "eight glass cards, no glass in the glass");
    await page.screenshot({ path: path.join(OUT, `${scheme}-0514-settings-index.png`) });

    // 2. a pill opens its card and closes the others; the header too; the phone remembers it
    await frame.locator('[data-foldgo="keys"]').click();
    await wait(500);
    ok(JSON.stringify(await opened(frame)) === '["keys"]' && await frame.locator('[data-foldgo="keys"].on').count() === 1, "the pill opens Keys and sources, alone");
    ok(await frame.locator("#coverage").evaluate((d) => d.tagName === "DETAILS" && !d.open) && flat(await frame.locator("#coverage summary").textContent()) === "Cosa c'è in ogni paese", `“Cosa c'è in ogni paese” there, closed (${flat(await frame.locator("#coverage summary").textContent())})`);
    const keysText = flat(await frame.locator("#fold-keys").innerText());
    ok(!keysText.includes("si inseriscono nelle opzioni dell'integrazione") && !keysText.includes("(La mia auto)"), `no “si inseriscono nelle opzioni dell'integrazione” any more (${keysText.slice(0, 300)})`);
    const box = frame.locator("#keys-edit");
    ok(flat(await box.locator("h3").innerText()).toLowerCase() === "chiavi (facoltative)" && await box.locator("[data-keyinput]").count() === 2, "Keys (optional): a field for each key");
    ok(await box.locator('[data-key="openchargemap"] [data-keyinput]').getAttribute("type") === "password", "the field is masked");
    if (!dark) {
      ok(flat(await box.locator('[data-key="openchargemap"] .vv').innerText()) === "chiave OCM non valida" && await box.locator('[data-key="openchargemap"] [data-keyinput]').getAttribute("placeholder") === "old0…dead", `the refused key: said, and only masked (${flat(await box.locator('[data-key="openchargemap"] .vv').innerText())})`);
    }
    ok(!(await frame.locator("body").innerText()).includes("old0-demo-key-0000-dead"), "the saved key never whole");
    await frame.locator("#fold-keys").evaluate((el) => el.scrollIntoView({ block: "start" }));
    await wait(400);
    await page.screenshot({ path: path.join(OUT, `${scheme}-0514-settings-keys.png`) });

    // 3. Test: 403 → refused, 200 → valid
    const ocm = box.locator('[data-key="openchargemap"]');
    await ocm.locator("[data-keyinput]").fill(BAD);
    await ocm.locator('[data-keyact="test"]').click();
    await frame.waitForFunction(() => document.querySelector('[data-key="openchargemap"] .keymsg')?.textContent.includes("rifiutata"), null, { timeout: 5000 });
    ok(flat(await ocm.locator(".keymsg").innerText()) === "✗ rifiutata (403)", `403: ${flat(await ocm.locator(".keymsg").innerText())}`);
    await ocm.locator("[data-keyinput]").fill(GOOD);
    await ocm.locator('[data-keyact="show"]').click();
    ok(await ocm.locator("[data-keyinput]").getAttribute("type") === "text", "👁 shows what was typed");
    await ocm.locator('[data-keyact="test"]').click();
    await frame.waitForFunction(() => document.querySelector('[data-key="openchargemap"] .keymsg')?.textContent.includes("valida"), null, { timeout: 5000 });
    ok(flat(await ocm.locator(".keymsg").innerText()) === "✓ chiave valida", "200: ✓ chiave valida");
    await page.screenshot({ path: path.join(OUT, `${scheme}-0514-settings-key-valid.png`) });

    // 4. Save: written, the source on, the field empty again with the key masked
    await ocm.locator('[data-keyact="save"]').click();
    await frame.waitForFunction(() => document.querySelector('[data-key="openchargemap"] .keymsg')?.textContent.includes("Salvata"), null, { timeout: 5000 });
    const saves = fake.calls.filter((c) => c.ws === "car_costs/key_save");
    ok(saves.length === 1 && saves[0].msg.source === "openchargemap" && fake.station.keys.openchargemap === GOOD, "saved in the integration");
    ok(flat(await ocm.locator(".vv").innerText()) === "salvata: e82f…3097" && await ocm.locator("[data-keyinput]").inputValue() === "", `masked: ${flat(await ocm.locator(".vv").innerText())}`);
    ok(!fake.station.ocmBad, "the source is on again, without restarting");
    await wait(1200);   // the page asked again
    ok(!(await frame.locator("body").innerText()).includes(GOOD), "the key is not shown whole after saving");

    // 5. Remove, after asking
    await ocm.locator('[data-keyact="remove"]').click();
    await frame.locator('[role="alertdialog"] [data-r="1"]').click();
    await frame.waitForFunction(() => document.querySelector('[data-key="openchargemap"] .keymsg')?.textContent.includes("rimossa"), null, { timeout: 5000 });
    ok(fake.station.keys.openchargemap === null && flat(await ocm.locator(".vv").innerText()) === "nessuna chiave", "removed");

    // 6. the card opened last is the one opened again on this phone
    await frame.locator('#fold-qr .foldhead').click();
    await wait(300);
    ok(JSON.stringify(await opened(frame)) === '["qr"]', "a header opens its card too");
    await frame.locator('#fold-qr .foldhead').click();
    await wait(300);
    ok(JSON.stringify(await opened(frame)) === "[]", "and closes it again");
    await frame.locator('[data-foldgo="alerts"]').click();
    await page.close();
    const again = await open(browser, fake, { dark, keep: context });
    ok(JSON.stringify(await opened(again.frame)) === '["alerts"]', "remembered on this phone: Alerts open again");
    await again.frame.locator('[data-foldgo="keys"]').click();
    await again.frame.locator("#coverage summary").click();
    await wait(300);
    ok(await again.frame.locator('#coverage [data-country="IT"]').isVisible(), "“Cosa c'è in ogni paese” opens when asked");
    ok(errors.length === 0 && again.errors.length === 0, `no errors ${[...errors, ...again.errors].join(" | ")}`);
    await context.close();
  }

  // 7. a user who is not an administrator: no keys, no fields, no admin parts
  console.log("\n== Settings for a user who is not an administrator (0.5.1b4) ==");
  fake.reset();
  fake.station.realFolds = true;
  fake.station.notAdmin = true;
  fake.station.keys = { openchargemap: "hide-demo-key-0000-0000", tankerkoenig: null };
  const guest = await open(browser, fake, { dark: false });
  const pills = (await guest.frame.locator(".setidx [data-foldgo]").allTextContents()).map((s) => flat(s).replace(/^\S+\s/, ""));
  ok(!pills.includes("Telefoni collegati") && !pills.includes("Avanzate") && !pills.includes("Avvisi") && pills.includes("Chiavi e fonti"), `not an administrator: ${pills.join(" · ")}`);
  await guest.frame.locator('[data-foldgo="keys"]').click();
  await wait(300);
  ok(await guest.frame.locator("#keys-edit, [data-keyinput]").count() === 0, "no key fields");
  ok(!fake.calls.some((c) => String(c.ws || "").startsWith("car_costs/key")), "the keys are not even asked");
  ok(!(await guest.frame.locator("body").innerText()).includes("hide-demo"), "no key shown");
  await guest.page.screenshot({ path: path.join(OUT, "light-0514-settings-guest.png") });
  await guest.context.close();

  // 8. the options' menu of the integration, as Home Assistant shows it (its own texts)
  for (const dark of [false, true]) {
    const scheme = dark ? "dark" : "light";
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT", colorScheme: scheme });
    const page = await context.newPage();
    const it = JSON.parse(fs.readFileSync(path.join(here, "../../custom_components/car_costs/translations/it.json"), "utf8"));
    for (const [name, html] of [["menu", optionsMenu(it, dark)], ["keys", keysForm(it, dark)]]) {
      await page.setContent(html);
      await wait(200);
      await page.screenshot({ path: path.join(OUT, `${scheme}-0514-options-${name}.png`) });
    }
    const menu = it.options.step.init.menu_options;
    ok(Object.keys(menu).join(",") === "car,roles,compare,purchase,fixed,energy,keys,map,app" && menu.keys === "🔑 Chiavi e fonti", `${scheme}: the menu of the options (${Object.values(menu).join(" · ")})`);
    await context.close();
  }
}

const HEAD = '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">';
const css = (dark) => `:root{color-scheme:${dark ? "dark" : "light"}}body{margin:0;font-family:Roboto,"Segoe UI",system-ui,sans-serif;background:${dark ? "#111" : "#fafafa"};color:${dark ? "#e1e1e1" : "#212121"}}
.top{height:56px;display:flex;align-items:center;padding:0 16px;gap:24px;font-size:20px;background:${dark ? "#101e24" : "#03a9f4"};color:#fff}
.dlg{position:fixed;inset:0;background:${dark ? "#1c1c1c" : "#fff"};display:flex;flex-direction:column}
.head{display:flex;align-items:center;gap:16px;padding:14px 16px;font-size:20px;font-weight:500}
.x{font-size:22px;opacity:.7}.body{padding:0 24px;overflow:auto;flex:1}
p{color:${dark ? "#9b9b9b" : "#727272"};font-size:14px;line-height:1.5}
.item{display:flex;align-items:center;justify-content:space-between;padding:14px 0;font-size:16px;border-bottom:1px solid ${dark ? "#333" : "#eee"}}
.item span:last-child{opacity:.5;font-size:20px}
label{display:block;font-size:12px;color:${dark ? "#9b9b9b" : "#727272"};margin:18px 0 4px}
.field{border-bottom:1px solid ${dark ? "#777" : "#888"};padding:10px 0;font-size:16px;display:flex;justify-content:space-between;background:${dark ? "#2a2a2a" : "#f5f5f5"};padding:16px 12px;border-radius:4px 4px 0 0}
.chk{display:flex;align-items:center;gap:12px;padding:6px 0;font-size:14px}.chk i{width:18px;height:18px;border-radius:2px;background:#03a9f4;display:inline-block}
.foot{display:flex;justify-content:flex-end;padding:12px 16px}.btn{color:#03a9f4;font-weight:500;letter-spacing:.06em;padding:8px 12px}
a{color:#03a9f4}`;

function optionsMenu(it, dark) {
  const step = it.options.step.init;
  const items = Object.entries(step.menu_options).filter(([k]) => k !== "roles");   // no car device in the demo
  return `${HEAD}<style>${css(dark)}</style><div class="dlg"><div class="head"><span class="x">✕</span>${step.title}</div>
    <div class="body"><p>${step.description}</p>${items.map(([, v]) => `<div class="item"><span>${v}</span><span>›</span></div>`).join("")}</div></div>`;
}

function keysForm(it, dark) {
  const step = it.options.step.keys;
  const description = step.description
    .replace("{ocm_link}", "#").replace("{tk_link}", "#")
    .replace(/\[([^\]]+)\]\(#\)/g, '<a href="#">$1</a>').replace(/\n\n/g, "</p><p>").replace(/\n/g, "<br>");
  const sources = ["MIMIT · IT · carburante – ok alle 06:10", "Open Charge Map · ovunque · colonnine – chiave OCM non valida", "Tankerkönig · DE · carburante – serve chiave", "OpenStreetMap · ovunque · colonnine – ok alle 06:10"];
  return `${HEAD}<style>${css(dark)}</style><div class="dlg"><div class="head"><span class="x">✕</span>${step.title}</div>
    <div class="body"><p>${description}</p>
    <label>${step.data.ocm_key}</label><div class="field"><span>••••••••••••••••••••</span><span>👁</span></div>
    <label>${step.data.tankerkoenig_key}</label><div class="field"><span></span><span>👁</span></div>
    <label>${step.data.sources_on}</label>${sources.map((s) => `<div class="chk"><i></i>${s}</div>`).join("")}</div>
    <div class="foot"><span class="btn">INVIA</span></div></div>`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await settingsB4Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
}
