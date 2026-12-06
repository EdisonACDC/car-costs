// 0.5.1b2: Settings → Alerts. "Kind" as pills in the glass of the app, only the kinds that suit
// the car, the sliders only for the kind chosen, the lists of Settings as a sheet from below with
// a ✓ apart, and sliders that do not jump while the page scrolls. In the Home Assistant panel of
// the fake Home Assistant, 390×844 (and 320 wide), light and dark. Run by run.mjs, or alone:
// node alerts_b2_checks.mjs. All the data is made up.
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake } from "./fake_ha.mjs";
import { overviewFirst } from "./start_page.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();

async function open(browser, fake, { dark, width = 390 }) {
  const context = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT", colorScheme: dark ? "dark" : "light" });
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
  if (!frame) throw new Error("the app did not open");
  await wait(800);
  await frame.locator('[data-tab="settings"].gear').first().click();
  await frame.locator("#alerts h3").waitFor({ state: "attached", timeout: 10000 });
  return { context, page, frame, errors };
}

const saved = (fake) => fake.calls.filter((c) => c.ws === "car_costs/refuel_alert").map((c) => c.msg.changes);

export async function alertsB2Checks({ browser, fake, ok, OUT }) {
  for (const dark of [false, true]) {
    const scheme = dark ? "dark" : "light";
    console.log(`\n== Settings → Alerts in glass (0.5.1b2), ${scheme} ==`);
    fake.reset();
    fake.station.alert = { on: true, kind: "both", battery_pct: 20, tank_pct: 25, radius_km: 3, notify: ["mobile_app_demo_anna"], grade: "e10", quiet: true, quiet_from: 22, quiet_to: 7 };
    const { context, page, frame, errors } = await open(browser, fake, { dark });
    await frame.locator("#alkind").waitFor({ timeout: 10000 });
    // 1. a plug-in hybrid: three pills, the chosen one full, no native list for the kind
    const pills = (await frame.locator("#alkind button").allTextContents()).map(flat);
    ok(pills.join("|") === "Batteria|Benzina|Batteria + benzina", `three pills (${pills.join("|")})`);
    ok(await frame.locator("#alkind button.on").innerText() === "Batteria + benzina" && await frame.locator('#alkind [aria-checked="true"]').count() === 1, "the chosen one is on, and only it");
    ok(!(await frame.locator("#alerts select#al-kind").count()) && !(await frame.locator("#alkind").innerText()).includes("✓") && !pills.includes("Diesel"), "no list, no ✓ in the text, no diesel for a petrol hybrid");
    const on = await frame.locator("#alkind button.on").evaluate((e) => [getComputedStyle(e).backgroundColor, getComputedStyle(document.documentElement).getPropertyValue("--acc").trim()]);
    ok(on[0] !== "rgba(0, 0, 0, 0)", `the chosen pill is filled (${on[0]}, primary ${on[1]})`);
    ok(await frame.locator("#al-bat").count() === 1 && await frame.locator("#al-tank").count() === 1, "both: both sliders");
    await frame.locator("#alerts").evaluate((el) => el.scrollIntoView({ block: "start" }));
    await wait(500);
    await page.screenshot({ path: path.join(OUT, `${scheme}-052-alerts-1.png`) });
    // 2. only the battery: no "Tank below", no fuel
    await frame.locator('[data-alkind="battery"]').click();
    await frame.locator('#alkind [data-alkind="battery"].on').waitFor({ timeout: 5000 });
    ok(await frame.locator("#al-bat").count() === 1 && !(await frame.locator("#al-tank").count()) && !(await frame.locator("#algrade").count()), "battery: only «Batteria sotto»");
    ok(saved(fake).some((c) => c.kind === "battery"), "the kind is saved");
    await frame.locator('[data-alkind="petrol"]').click();
    await frame.locator('#alkind [data-alkind="petrol"].on').waitFor({ timeout: 5000 });
    ok(!(await frame.locator("#al-bat").count()) && await frame.locator("#al-tank").count() === 1, "petrol: only «Serbatoio sotto»");
    const grades = (await frame.locator("#algrade button").allTextContents()).map(flat);
    ok(grades.join("|") === "Super E10|Super E5", `fuel as pills too (${grades.join("|")})`);
    await frame.locator('[data-algrade="e5"]').click();
    await frame.locator('#algrade [data-algrade="e5"].on').waitFor({ timeout: 5000 });
    ok(saved(fake).some((c) => c.grade === "e5"), "the fuel is saved");

    // 3. the lists: a glass button, a sheet from below with a ✓ apart on the chosen one
    const quiet = frame.locator("#al-qfrom + .gsel");
    ok(await quiet.count() === 1 && flat(await quiet.innerText()).startsWith("22:00"), "the hour is a glass button");
    await quiet.scrollIntoViewIfNeeded();
    await quiet.click();
    await frame.locator(".picksheet.in").waitFor({ timeout: 5000 });
    const chosen = frame.locator('.picksheet [aria-selected="true"]');
    ok(flat(await chosen.locator("span").innerText()) === "22:00" && await chosen.locator(".tick").innerText() === "✓", "the ✓ is apart, on the chosen hour");
    const tickRight = await chosen.evaluate((b) => b.querySelector(".tick").getBoundingClientRect().right > b.getBoundingClientRect().right - 40);
    ok(tickRight, "the ✓ is on the right");
    const sheet = await frame.locator(".picksheet").evaluate((e) => [getComputedStyle(e).position, getComputedStyle(e).bottom, e.querySelector("h2").getBoundingClientRect().top >= e.getBoundingClientRect().top]);
    ok(sheet[0] === "fixed" && sheet[1] === "0px" && sheet[2], `a sheet from below, its title in sight (${sheet})`);
    const centred = await frame.locator(".picklist").evaluate((l) => { const on = l.querySelector('[aria-selected="true"]').getBoundingClientRect(), box = l.getBoundingClientRect(); return on.top >= box.top && on.bottom <= box.bottom; });
    ok(centred, "the chosen hour is in sight in the list");
    await wait(400);
    await page.screenshot({ path: path.join(OUT, `${scheme}-052-alerts-2-sheet.png`) });
    await frame.locator('.picksheet [data-v="23"]').click();
    await frame.locator(".picksheet").waitFor({ state: "detached", timeout: 5000 });
    await wait(300);
    ok(saved(fake).some((c) => c.quiet_from === 23), "the hour picked is saved");
    ok(flat(await frame.locator("#al-qfrom + .gsel").innerText()).startsWith("23:00"), "and shown");
    // the other lists of Settings too (the start page)
    ok(await frame.locator("#start-tab + .gsel").count() === 1, "«Pagina iniziale» in the same glass");

    // 4. the sliders: a touch that turns into a scroll puts the value back and saves nothing
    const before = saved(fake).length;
    const moved = await frame.locator("#al-tank").evaluate(async (r) => {
      const at = r.getBoundingClientRect();
      const ev = (type, x, y) => r.dispatchEvent(new PointerEvent(type, { bubbles: true, clientX: x, clientY: y, pointerType: "touch", isPrimary: true }));
      const was = r.value;
      ev("pointerdown", at.left + at.width * 0.9, at.top + 5);
      r.value = "80"; r.dispatchEvent(new Event("input", { bubbles: true }));  // the jump of a touch
      ev("pointermove", at.left + at.width * 0.9, at.top + 60);  // the finger goes up the page
      ev("pointercancel", at.left + at.width * 0.9, at.top + 60);
      r.dispatchEvent(new Event("change", { bubbles: true }));
      await new Promise((ok) => setTimeout(ok, 600));
      return [was, r.value, document.querySelector("#al-tank-v").textContent];
    });
    ok(moved[0] === moved[1] && moved[2] === `${moved[0]} %`, `a scroll does not move the slider (${moved.join(" → ")})`);
    ok(saved(fake).length === before, "and nothing is saved");
    const dragged = await frame.locator("#al-tank").evaluate(async (r) => {
      const at = r.getBoundingClientRect();
      const ev = (type, x, y) => r.dispatchEvent(new PointerEvent(type, { bubbles: true, clientX: x, clientY: y, pointerType: "touch", isPrimary: true }));
      ev("pointerdown", at.left + 10, at.top + 5);
      ev("pointermove", at.left + 60, at.top + 6);  // sideways: a drag
      r.value = "40"; r.dispatchEvent(new Event("input", { bubbles: true }));
      ev("pointerup", at.left + 60, at.top + 6);
      r.dispatchEvent(new Event("change", { bubbles: true }));
      await new Promise((ok) => setTimeout(ok, 600));
      return r.value;
    });
    ok(dragged === "40" && saved(fake).some((c) => c.tank_pct === 40), "a drag sideways changes and saves it");
    ok(await frame.locator("label[for=al-tank]").count() === 1 && await frame.locator("#al-tank").evaluate((r) => getComputedStyle(r).touchAction) === "pan-y", "the page scrolls over the slider");
    ok(!errors.length, `no errors (${errors.join(" | ")})`);
    await context.close();
  }

  // 5. an electric car: nothing to choose; a combustion car: petrol or diesel
  console.log("\n== Alerts: the kinds of each car (0.5.1b2) ==");
  fake.reset();
  fake.station.alertVehicle = "electric";
  fake.station.alert = { on: true, kind: "both", battery_pct: 20, tank_pct: 25, radius_km: 3, notify: [], grade: "e10", quiet: false, quiet_from: 22, quiet_to: 7 };
  let opened = await open(browser, fake, { dark: false });
  await opened.frame.locator("#al-bat").waitFor({ timeout: 10000 });
  ok(!(await opened.frame.locator("#alkind").count()) && !(await opened.frame.locator("#al-tank").count()), "electric: no kind to choose, only the battery");
  await opened.context.close();
  fake.station.alertVehicle = "combustion";
  fake.station.alert = { on: true, kind: "diesel", battery_pct: 20, tank_pct: 25, radius_km: 3, notify: [], grade: "e10", quiet: false, quiet_from: 22, quiet_to: 7 };
  opened = await open(browser, fake, { dark: false, width: 320 });
  await opened.frame.locator("#alkind").waitFor({ timeout: 10000 });
  const kinds = (await opened.frame.locator("#alkind button").allTextContents()).map(flat);
  ok(kinds.join("|") === "Benzina|Diesel" && !(await opened.frame.locator("#al-bat").count()), `combustion: petrol or diesel (${kinds.join("|")})`);
  await opened.context.close();

  // 6. a narrow phone: the three pills in two rows, nothing out of the box
  fake.reset();
  fake.station.alert = { on: true, kind: "both", battery_pct: 20, tank_pct: 25, radius_km: 3, notify: [], grade: "e10", quiet: false, quiet_from: 22, quiet_to: 7 };
  opened = await open(browser, fake, { dark: false, width: 320 });
  await opened.frame.locator("#alkind").waitFor({ timeout: 10000 });
  const rows = await opened.frame.locator("#alkind button").evaluateAll((els) => new Set(els.map((e) => Math.round(e.getBoundingClientRect().top))).size);
  const inside = await opened.frame.locator("#alkind").evaluate((g) => [...g.children].every((b) => b.getBoundingClientRect().right <= g.getBoundingClientRect().right + 0.5));
  ok(rows === 2 && inside, `320 wide: two rows, inside the box (${rows} rows)`);
  await opened.frame.locator("#alerts").evaluate((el) => el.scrollIntoView({ block: "start" }));
  await wait(400);
  await opened.page.screenshot({ path: path.join(OUT, "light-052-alerts-320.png") });
  await opened.context.close();
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await alertsB2Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
}
