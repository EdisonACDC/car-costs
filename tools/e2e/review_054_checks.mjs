// 0.5.4b1 (HACS review, point 3): names chosen by the user are shown as text, never as markup:
// a car, a station, a note and a card called `Passat "B8" <img src=x onerror=...>` break nothing
// and run nothing, on every screen. 390×844, light and dark. All the data is made up.
import { startFake, LINK_CODE } from "./fake_ha.mjs";

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
export const HOSTILE = `Passat "B8" 'x' <img src=x onerror="window.__xss=1"><script>window.__xss=2</script>`;

async function open(browser, fake, scheme) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
  await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("dialog", (d) => { errors.push(`dialog: ${d.message()}`); d.dismiss(); });
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector('#tabs [data-tab="log"], #install-go');
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector('#tabs [data-tab="log"]');
  return { context, page, errors };
}

const injected = (page) => page.evaluate(() => ({
  imgs: document.querySelectorAll('img[src="x"]').length,
  handlers: document.querySelectorAll("[onerror]").length,
  scripts: [...document.querySelectorAll("script")].filter((s) => s.textContent.includes("__xss")).length,
  flag: window.__xss ?? null,
}));

export async function review054Checks({ browser, fake, ok }) {
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== Names are text, not markup (0.5.4b1), ${scheme} ==`);
    fake.reset();
    fake.hostile(HOSTILE);
    const { context, page, errors } = await open(browser, fake, scheme);
    await wait(900);
    for (const tab of ["overview", "charts", "log", "map", "settings"]) {
      const go = tab === "charts" ? page.locator('[data-goto="charts"]').first() : page.locator(`#tabs [data-tab="${tab}"]`);
      if (!(await go.count())) continue;
      await go.dispatchEvent("click");
      await wait(700);
      const seen = await injected(page);
      ok(seen.imgs === 0 && seen.handlers === 0 && seen.scripts === 0 && seen.flag === null, `${tab}: nothing was injected (${JSON.stringify(seen)})`);
    }
    // the chart still draws, and its tooltip shows the name as it was typed
    await page.locator("#tabs [data-tab=overview]").dispatchEvent("click");
    await wait(500);
    await page.locator('[data-goto="charts"]').first().dispatchEvent("click");
    await wait(700);
    const bars = page.locator('.chart svg[aria-label] g.tap');
    ok((await bars.count()) > 0, "the bars chart is drawn");
    const label = await page.locator("svg[aria-label]").first().getAttribute("aria-label");
    ok(label.includes('"B8"') && label.includes("<img"), `its label keeps the quotes and the tag as text (${label.slice(0, 60)})`);
    await bars.first().dispatchEvent("click");
    const readout = await page.locator("[data-readout]").first().textContent();
    ok(readout.includes("<img") && readout.includes('"B8"'), "the tooltip shows the name as typed");
    // an entry with such a station or note, opened
    await page.locator("#tabs [data-tab=log]").dispatchEvent("click");
    await wait(600);
    await page.locator(".row").first().dispatchEvent("click");
    await wait(600);
    const seen = await injected(page);
    ok(seen.imgs === 0 && seen.flag === null, "an entry opened: still nothing injected");
    ok(!errors.length, `no errors, no dialogs${errors.length ? `: ${errors.join(" | ")}` : ""}`);
    await context.close();
  }
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, "/")}` || process.argv[1]?.endsWith("review_054_checks.mjs")) {
  const { chromium } = await import("playwright");
  const fake = await startFake();
  const browser = await chromium.launch();
  let failures = 0;
  const ok = (c, m) => { console.log(`  ${c ? "ok  " : "FAIL"} ${m}`); if (!c) failures++; };
  await review054Checks({ browser, fake, ok });
  await browser.close(); await fake.close();
  console.log(failures ? `\n${failures} check(s) FAILED` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
}
