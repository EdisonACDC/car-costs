// 0.5.0b10: "only my car", "my old car", "a reference car", and the car as the first page.
// Run by run.mjs, or alone: node compare_checks.mjs. Made-up cars and numbers.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "it-IT" };

// the first time with the link made in the panel, then as an installed phone app
async function open(page, fake, query = "") {
  const first = !(await page.evaluate(() => location.href.startsWith("http")).catch(() => false));
  await page.goto(`${fake.url}/car-costs${query}${first ? `#c=${LINK_CODE}` : ""}`);
  await page.waitForSelector(".view, #install-go");
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector(".view");
  await wait(500);
}
const view = (page) => page.locator(".view").getAttribute("class");

export async function compareChecks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });

  // ---------------------------------------------------------------- the first page
  console.log("\n== start page (0.5.0b10) ==");
  fake.reset();
  let context = await browser.newContext({ ...PHONE, colorScheme: "light", carFirst: true });
  let page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await open(page, fake);
  ok((await view(page)).includes("v-car"), "with a car, the app opens on the Car tab");
  const order = await page.locator("#tabs [data-tab]").evaluateAll((b) => b.map((x) => x.dataset.tab));
  ok(order[0] === "car" && order[1] === "overview", `in the bottom bar Car comes first, then the overview (${order.join(", ")})`);
  await shot(page, "light-20-start-car");

  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.waitForSelector("#start-tab");
  const options = await page.locator("#start-tab option").evaluateAll((o) => o.map((x) => `${x.value}:${x.textContent}`));
  ok(options.join("|") === "car:Auto|overview:Panoramica|map:Mappa|last:Ultima aperta" && await page.inputValue("#start-tab") === "car", `"Pagina iniziale": ${options.join(" | ")}`);
  await page.selectOption("#start-tab", "overview");
  await open(page, fake);
  ok((await view(page)).includes("v-overview"), "chosen Overview: the app opens there");
  await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
  await page.selectOption("#start-tab", "last");
  await page.click('#tabs [data-tab="map"]');
  await wait(500);
  await open(page, fake);
  ok((await view(page)).includes("v-map"), "chosen \"Ultima aperta\": the map, as it was left");
  await context.close();

  // without a car, and from a notice: the overview
  fake.reset();
  fake.station.hasCar = false;
  context = await browser.newContext({ ...PHONE, colorScheme: "light", carFirst: true });
  page = await context.newPage();
  await open(page, fake);
  ok((await view(page)).includes("v-overview"), "without a linked car the overview opens");
  await context.close();
  fake.reset();
  context = await browser.newContext({ ...PHONE, colorScheme: "light", carFirst: true });
  page = await context.newPage();
  await open(page, fake, "?add=charge");
  ok((await view(page)).includes("v-overview") && await page.locator(".sheet.in").count() === 1, "a notice's link opens its own page (the form to enter the charge), not the car");
  await context.close();

  // ---------------------------------------------------------------- the three modes
  for (const [mode, label] of [["none", "only my car"], ["reference", "a reference car"], ["old_car", "my old car"]]) {
    for (const scheme of ["light", "dark"]) {
      console.log(`\n== ${label}, ${scheme} ==`);
      fake.reset();
      fake.station.compare = mode === "old_car" ? null : mode;
      context = await browser.newContext({ ...PHONE, colorScheme: scheme });
      page = await context.newPage();
      page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
      await open(page, fake);
      const text = await page.locator(".view").innerText();
      const name = `${scheme}-21-${mode}`;
      if (mode === "none") {
        ok(!/Risparmiato|ripagato|pareggio|Passat|auto vecchia/i.test(text), "no \"Risparmiato\", \"ripagato\", break-even or old car (not even in the payment card): hidden, not at zero");
        const hero = await page.locator("#spend-hero").innerText();
        ok(/speso/i.test(hero) && hero.includes("questo mese") && hero.includes("km fatti"), `the hero: spent, this month, km (${hero.replace(/\s+/g, " ")})`);
        ok(await page.locator("#realcost").count() === 1 && await page.locator("#per100").count() === 1, "real cost of the km, tank / battery and €/100 km are there");
        const next = await page.locator("#next-fixed").innerText();
        ok(next.includes("Assicurazione") && next.includes("480"), `the next fixed cost (${next.replace(/\s+/g, " ")})`);
        ok(await page.locator("#payment").count() === 1 && await page.locator("#p-saved").count() === 0, "the payment card, without \"saved\"");
        const tco = await page.locator("#tco").innerText();
        ok(/costo totale di possesso/i.test(tco) && tco.includes("al mese") && tco.includes("al km"), "the total cost of ownership, a month and a km");
        ok(await page.locator(".vs, .ring").count() === 0, "no bars against another car, no ring");
      } else if (mode === "reference") {
        const hero = await page.locator("#ref-hero").innerText();
        ok(/con diesel media avresti speso/i.test(hero) && /in (più|meno) di te/.test(hero), `"Con Diesel media avresti speso X (±Y)" (${hero.replace(/\s+/g, " ")})`);
        ok(!/ripagato|pareggio/i.test(text) && await page.locator(".ring").count() === 0, "nothing to pay back: no ring, no break-even");
        ok(await page.locator("#p-saved").count() === 0, "the payment card, without \"saved\"");
      } else {
        ok(/risparmiato/i.test(text) && /ripagato/i.test(text) && await page.locator(".ring").count() === 1, "my old car: saved, paid back and break-even, as before");
      }
      await wait(600);
      await shot(page, name);
      // the charts
      await page.click('#tabs [data-tab="overview"]'); await page.click('.seg [data-goto="charts"]');
      await wait(700);
      const charts = await page.locator(".view").innerText();
      if (mode === "none") {
        ok(!/risparmio cumulato|Passat/i.test(charts) && /spesa al mese per categoria/i.test(charts) && /€\/100 km nel tempo/i.test(charts) && /prezzi pagati/i.test(charts), "charts: spending by kind, €/100 km, prices paid; no savings");
        await shot(page, `${name}-charts`);
      } else ok(/costo dei km al mese/i.test(charts) && /€\/100 km nel tempo/i.test(charts), "charts: as before, with the other car");
      await page.click('#tabs [data-tab="overview"]'); await page.click('[data-tab="settings"]:visible'); // from Spese: the gear (on the map there is none)
      await wait(400);
      const mineMode = await page.locator("#s-mode").innerText();
      ok(mineMode.includes({ none: "Solo le spese", reference: "Con un'auto di riferimento", old_car: "Con la vecchia auto" }[mode]), `settings show the mode (${mineMode.replace(/\s+/g, " ")})`);
      await context.close();
    }
  }
  ok(errors.length === 0, "no page errors" + errors.join(" | "));
}

// alone: its own fake Home Assistant and browser
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await compareChecks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
