// 0.5.1: the keys from the app on Home Assistant opened over http (http://ha-demo.test:8123
// here; any address that is not https nor localhost): the clipboard cannot be read there, so no
// "Paste" button that does nothing, but "incolla con Ctrl+V". The masked value shown (e82f…3097)
// is never saved; the same key for Open Charge Map and Tankerkönig is said. On https (localhost
// counts as such) "Paste" stays. 390×844, light and dark. Run by run.mjs, or alone:
// node keys_051_checks.mjs. All the data is made up.
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();
const SAVED = "e82f0000-demo-0000-0000-000000003097";   // made up
const HOST = "ha-demo.test";

async function open(browser, url, dark) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT", colorScheme: dark ? "dark" : "light" });
  await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); localStorage.setItem("car_costs_settings_open", "keys"); } catch { /* none */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await page.goto(`${url}/host?dark=${dark ? 1 : 0}&narrow=1&lang=it`);
  let frame = null;
  for (let i = 0; i < 80 && !frame; i++) {
    const found = page.frames().find((f) => f.url().includes("car_costs_static"));
    if (found && (await found.evaluate(() => !!document.querySelector("#tabs")).catch(() => false))) frame = found;
    else await wait(250);
  }
  if (!frame) throw new Error("the app did not open");
  await wait(800);
  await frame.locator('[data-tab="settings"].gear').first().click();
  await frame.locator('[data-foldgo="keys"]').click();
  await frame.locator("#keys-edit [data-key]").first().waitFor({ timeout: 10000 });
  return { context, page, frame, errors };
}

export async function keys051Checks({ fake, ok, OUT }) {
  const port = new URL(fake.url).port;
  // a name that is not localhost: the page is not a secure context, as http://homeassistant.local
  const browser = await chromium.launch({ args: [`--host-resolver-rules=MAP ${HOST} 127.0.0.1`] });
  try {
    for (const dark of [false, true]) {
      const scheme = dark ? "dark" : "light";
      console.log(`\n== Keys from the app over http (0.5.1), ${scheme} ==`);
      fake.reset();
      fake.station.realFolds = true;
      fake.station.keys = { openchargemap: SAVED, tankerkoenig: null };
      const { context, page, frame, errors } = await open(browser, `http://${HOST}:${port}`, dark);
      ok(!(await frame.evaluate(() => window.isSecureContext)), "http://ha-demo.test is not a secure context");
      const box = frame.locator("#keys-edit");
      ok(await box.locator('[data-keyact="paste"]').count() === 0, "no Paste button that would do nothing");
      const hint = flat(await box.locator(".keyhint").first().textContent());
      ok(/incolla con Ctrl\+V/.test(hint), `says how: ${hint}`);

      // the masked value, typed or pasted back: never saved, never tested
      const ocm = box.locator('[data-key="openchargemap"]');
      const masked = await ocm.locator("[data-keyinput]").getAttribute("placeholder");
      ok(masked === "e82f…3097", `the saved key only masked (${masked})`);
      await ocm.locator("[data-keyinput]").fill(masked);
      await ocm.locator('[data-keyact="save"]').click();
      await wait(300);
      const said = flat(await ocm.locator(".keymsg").textContent());
      ok(/chiave mascherata/.test(said), `the masked value is not a key: ${said}`);
      ok(!fake.calls.some((c) => c.ws === "car_costs/key_save") && fake.station.keys.openchargemap === SAVED, "nothing saved, the key as it was");
      await ocm.locator("[data-keyinput]").fill("e82f...3097");
      await ocm.locator('[data-keyact="test"]').click();
      await wait(300);
      ok(!fake.calls.some((c) => c.ws === "car_costs/key_test"), "nor tested");
      await page.screenshot({ path: path.join(OUT, `${scheme}-0516-keys-http.png`) });

      // the same key for Tankerkönig: saved, and said
      const tk = box.locator('[data-key="tankerkoenig"]');
      await tk.locator("[data-keyinput]").fill(SAVED);
      await tk.locator('[data-keyact="save"]').click();
      await frame.waitForFunction(() => !!document.querySelector('#keys-edit [data-key="tankerkoenig"] .keywarn'), null, { timeout: 5000 }).catch(() => {});
      const warn = flat(await tk.locator(".keywarn").textContent().catch(() => ""));
      ok(/Questa è la chiave di Open Charge Map/.test(warn), `the same key, said: ${warn}`);
      ok(await ocm.locator(".keywarn").count() === 1, "on both");
      ok(/controlla/.test(flat(await tk.locator(".keymsg").textContent())), `and on saving: ${flat(await tk.locator(".keymsg").textContent())}`);
      ok(!(await frame.locator("body").innerText()).includes(SAVED), "the key never whole");
      await tk.evaluate((el) => el.scrollIntoView({ block: "center" }));
      await wait(300);
      await page.screenshot({ path: path.join(OUT, `${scheme}-0516-keys-same.png`) });
      ok(!errors.length, `no errors in the page${errors.length ? `: ${errors.join(" | ")}` : ""}`);
      await context.close();
    }

    // on https (localhost counts) Paste stays
    fake.reset();
    fake.station.realFolds = true;
    const secure = await open(browser, fake.url, false);
    ok(await secure.frame.evaluate(() => window.isSecureContext) && await secure.frame.locator('#keys-edit [data-keyact="paste"]').count() === 2, "in a secure context Paste is there");
    ok(await secure.frame.locator("#keys-edit .keyhint").count() === 0, "and no Ctrl+V note");
    await secure.context.close();
  } finally {
    await browser.close();
  }
}

/** 0.5.1: MySkoda could not sign in to Škoda: the Car tab says so (made-up state). */
export async function carLink051Checks({ browser, fake, ok, OUT }) {
  for (const dark of [false, true]) {
    const scheme = dark ? "dark" : "light";
    console.log(`
== Car tab, the car's integration not connected (0.5.1), ${scheme} ==`);
    fake.reset();
    fake.station.carLink = { integration: "MySkoda", maker: "Škoda", reason: "auth" };
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT", colorScheme: dark ? "dark" : "light" });
    await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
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
    await frame.locator('#tabs [data-tab="car"]').click();
    await frame.locator("#car-link").waitFor({ timeout: 10000 });
    const text = flat(await frame.locator("#car-link").textContent());
    ok(text === "⚠️ MySkoda non collegata (accesso Škoda non riuscito) – i dati dell'auto torneranno da soli.", `said why: ${text}`);
    ok(await frame.locator("#card-battery").count() === 0, "no empty battery card");
    await page.screenshot({ path: path.join(OUT, `${scheme}-0517-car-link.png`) });
    fake.station.carLink = { integration: "MySkoda", maker: "Škoda", reason: "down" };
    ok(!errors.length, `no errors in the page${errors.length ? `: ${errors.join(" | ")}` : ""}`);
    await context.close();
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = await chromium.launch();
  try { await keys051Checks({ fake, ok, OUT }); await carLink051Checks({ browser, fake, ok, OUT }); } finally { await browser.close(); await fake.close(); }
  console.log(failures ? `\n${failures} FAILED` : "\nall ok");
  process.exit(failures ? 1 : 0);
}
