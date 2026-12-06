// 0.5.0rc6: the bar at the bottom. One set of SVG icons, a word under each, the page shown on a
// pill, the "+" raised in the middle (Auto · Spese · ＋ · Mappa · Registro; the charts inside Spese,
// the settings behind the gear of each header); the rail on a computer. Screenshots at 390×844 and
// 375×667, light and dark, each page shown. Run by run.mjs, or alone: node rc6_checks.mjs.
import { chromium } from "playwright";
import { overviewFirst } from "./start_page.mjs";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const flat = (s) => String(s || "").replace(/\s+/g, " ").trim();
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1";

async function open(browser, fake, { width, height, scheme, mobile = true }) {
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2, isMobile: mobile, hasTouch: mobile, colorScheme: scheme, locale: "it-IT", ...(mobile ? { userAgent: IPHONE } : {}) });
  await context.addInitScript(() => { try { Object.defineProperty(navigator, "standalone", { value: true }); } catch { /* already */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector(".hero, #install-go");
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector("#tabs:not([hidden]) [data-tab]");
  return { context, page, errors };
}

/** What the bar shows: its places, the one shown, the words, whether a word is cut, the icons. */
const barState = (page) => page.evaluate(() => {
  const nav = document.querySelector("#tabs");
  const shown = [...nav.querySelectorAll("button")].filter((b) => b.offsetParent !== null).sort((a, b) => { const r = a.getBoundingClientRect(), q = b.getBoundingClientRect(); return Math.abs(r.top - q.top) > 30 ? r.top - q.top : r.left - q.left; });
  return {
    places: shown.map((b) => b.dataset.tab || b.id),
    on: shown.filter((b) => b.classList.contains("on")).map((b) => b.dataset.tab),
    words: shown.map((b) => { const i = b.querySelector("i"); return i && i.getBoundingClientRect().width > 2 ? i.textContent : ""; }),
    cut: shown.map((b) => b.querySelector("i")).filter((i) => i && i.getBoundingClientRect().width > 2 && i.scrollWidth > i.clientWidth + 1).map((i) => i.textContent),
    svgs: shown.map((b) => b.querySelector("svg")?.getAttribute("width")),
    emoji: /[\u{1F300}-\u{1FAFF}◉☰⌖▤⚙]/u.test(nav.textContent),
    names: shown.map((b) => b.getAttribute("aria-label") || b.textContent.trim()),
    small: shown.filter((b) => { const r = b.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).map((b) => b.dataset.tab || b.id),
    height: Math.round(nav.getBoundingClientRect().height),
    pill: (() => { const ic = nav.querySelector("button.on .ic"); return ic ? getComputedStyle(ic).backgroundColor : null; })(),
    color: { on: getComputedStyle(nav.querySelector("button.on") || nav).color, off: getComputedStyle(nav.querySelector("button:not(.on):not(.fab)")).color },
  };
});

export async function rc6Checks({ browser, fake, ok, OUT }) {
  const shot = (page, name) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  for (const [width, height, size] of [[390, 844, "390"], [375, 667, "375"]]) {
    for (const scheme of ["light", "dark"]) {
      console.log(`\n== the bar (0.5.0rc6), ${size}, ${scheme} ==`);
      fake.reset();
      const s = await open(browser, fake, { width, height, scheme });
      const P = (n) => `${scheme}-44${n}-${size}`;
      let b = await barState(s.page);
      ok(b.places.join(" ") === "car overview fab map log", `Auto · Spese · ＋ · Mappa · Registro (${b.places.join(" ")})`);
      ok(!b.emoji && b.svgs.every((w) => w === "24" || w === "28"), `SVG icons only, 24 px (+ 28 px), no emoji or symbols (${b.svgs.join(",")})`);
      ok(b.height === 64, `64 px high (${b.height})`);
      ok(!b.small.length, `every place at least 44 px (${b.small.join(",")})`);
      ok(b.names.every(Boolean), `every place has a name (${b.names.join(" | ")})`);
      ok(b.pill && b.pill !== "rgba(0, 0, 0, 0)", `the page shown on a pill (${b.pill})`);
      // each page shown
      for (const [tab, word] of [["car", "Auto"], ["overview", "Spese"], ["map", "Mappa"], ["log", "Registro"]]) {
        await s.page.click(`#tabs [data-tab="${tab}"]`);
        await wait(tab === "map" ? 900 : 350);
        b = await barState(s.page);
        ok(b.on.join() === tab, `${word}: shown (${b.on.join()})`);
        ok(!b.cut.length, `${word}: no word cut (${b.cut.join(",")})`);
        if (size === "390") ok(b.words.filter(Boolean).join(" ") === "Auto Spese Mappa Registro", `390 px: a word under each (${b.words.filter(Boolean).join(" ")})`);
        else ok(b.words.filter(Boolean).join(" ") === word, `375 px: only the word of the page shown (${b.words.filter(Boolean).join(" ")})`);
        await shot(s.page, P(`-${tab}`));
      }
      // the charts are in Spese
      await s.page.click('#tabs [data-tab="overview"]');
      await s.page.waitForSelector(".seg [data-goto=charts]");
      const seg = flat(await s.page.locator(".seg").innerText());
      ok(seg === "Riepilogo Grafici", `Spese: «Riepilogo · Grafici» (${seg})`);
      await s.page.click('.seg [data-goto="charts"]');
      await s.page.waitForSelector(".v-charts .seg button.on[data-goto=charts]");
      b = await barState(s.page);
      ok(b.on.join() === "overview", "the charts: Spese stays shown in the bar");
      await shot(s.page, P("-charts"));
      // the settings: the gear in the header
      const gear = s.page.locator(".view header.top .gear");
      ok(await gear.count() === 1 && (await gear.getAttribute("aria-label")) === "Impostazioni", "the gear in the header: «Impostazioni»");
      await gear.click();
      await s.page.waitForSelector(".v-settings");
      ok(await s.page.locator(".v-settings header.top .gear.on").count() === 1, "the settings: the gear lit");
      await shot(s.page, P("-settings"));
      // the "+"
      await s.page.click("#fab");
      await s.page.waitForSelector(".sheet.in .choice");
      const menu = flat(await s.page.locator(".sheet.in").innerText());
      ok(["rifornimento", "ricarica", "scontrino", "ricevuta pdf"].every((w) => menu.toLowerCase().includes(w)), `«+»: Rifornimento · Ricarica · Foto scontrino · Ricevuta PDF (${menu.slice(0, 120)})`);
      ok((await s.page.locator("#fab").getAttribute("aria-label")) === "Aggiungi", "«+» is called «Aggiungi»");
      await shot(s.page, P("-plus"));
      await s.page.keyboard.press("Escape");
      // the order of the keyboard
      const order = await s.page.evaluate(() => [...document.querySelectorAll("#tabs button")].filter((x) => x.offsetParent).map((x) => x.tabIndex));
      ok(order.every((n) => n === 0), "the keyboard goes through the bar in order");
      ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
      await s.context.close();
    }
  }

  // ---------------------------------------------------------------- the other way: 6 pages + "+", for the PR
  console.log("\n== the bar with six pages, for comparing (0.5.0rc6) ==");
  for (const scheme of ["light", "dark"]) {
    fake.reset();
    const s = await open(browser, fake, { width: 390, height: 844, scheme });
    await s.page.evaluate(() => {
      const nav = document.querySelector("#tabs");
      const settings = nav.querySelector(".rail-only");
      settings.classList.remove("rail-only");
      nav.querySelector('[data-tab="overview"] i').textContent = "Spese";
      const charts = nav.querySelector('[data-tab="map"]').cloneNode(true);
      charts.dataset.tab = "charts";
      charts.classList.remove("on");
      charts.querySelector("i").textContent = "Grafici";
      charts.querySelector(".ic").innerHTML = '<svg class="ico" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/></svg>';
      nav.querySelector('[data-tab="log"]').after(charts);
      nav.append(settings);
    });
    await wait(200);
    const words = await s.page.$$eval("#tabs button i", (els) => els.filter((i) => i.offsetParent).map((i) => [i.textContent, i.scrollWidth > i.clientWidth + 1]));
    ok(words.length === 6, `six pages and «+» (${words.map((w) => w[0]).join(" · ")})`);
    console.log(`  info six pages: cut words ${words.filter((w) => w[1]).map((w) => w[0]).join(", ") || "none"}`);
    await shot(s.page, `${scheme}-449-six-pages`);
    await s.context.close();
  }

  // ---------------------------------------------------------------- a computer: the rail
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== the rail on a computer (0.5.0rc6), ${scheme} ==`);
    fake.reset();
    const s = await open(browser, fake, { width: 1280, height: 800, scheme, mobile: false });
    const rail = await barState(s.page);
    ok(rail.places.join(" ") === "fab car overview map log settings", `the rail: ＋ · Auto · Spese · Mappa · Registro · Impostazioni (${rail.places.join(" ")})`);
    ok(rail.words.filter(Boolean).join(" ") === "Auto Spese Mappa Registro Impost." && !rail.cut.length, `the same words (${rail.words.filter(Boolean).join(" ")})`);
    ok(!rail.emoji && rail.svgs.every((w) => w === "24" || w === "28"), "the same icons");
    ok(!(await s.page.locator(".view header.top .gear").isVisible()), "no gear in the header: the settings are in the rail");
    const box = await s.page.locator("#tabs").boundingBox();
    ok(box.x < 40 && box.height > box.width, `on the left, upright (${Math.round(box.x)}, ${Math.round(box.width)}×${Math.round(box.height)})`);
    await s.page.click('[data-tab="settings"]:visible');
    await s.page.waitForSelector(".v-settings");
    ok((await barState(s.page)).on.join() === "settings", "Impostazioni shown in the rail");
    await shot(s.page, `${scheme}-448-rail`);
    await s.page.click('#tabs [data-tab="overview"]');
    await s.page.click('.seg [data-goto="charts"]');
    await wait(400);
    await shot(s.page, `${scheme}-448-rail-charts`);
    ok(!s.errors.length, `no errors (${s.errors.join(" | ")})`);
    await s.context.close();
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const OUT = path.join(here, "shots");
  fs.mkdirSync(OUT, { recursive: true });
  let failures = 0;
  const ok = (cond, msg) => { if (cond) console.log(`  ok   ${msg}`); else { failures++; console.log(`  FAIL ${msg}`); } };
  const fake = await startFake();
  const browser = overviewFirst(await chromium.launch());
  try { await rc6Checks({ browser, fake, ok, OUT }); } catch (e) { failures++; console.log(`  FAIL ${e.stack || e}`); }
  await browser.close();
  await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
