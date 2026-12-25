// 0.5.5b3: an icon chosen for a charge, shown in the history. 390×844. All the data is made up.
import path from "node:path";
import { LINK_CODE } from "./fake_ha.mjs";

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export async function chargeIconChecks({ browser, fake, ok, OUT }) {
  console.log("\n== A charge's icon (0.5.5b3) ==");
  fake.reset();
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: "it-IT" });
  await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector('#tabs [data-tab="log"], #install-go');
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector('#tabs [data-tab="log"]');
  const sent = (name) => fake.calls.filter((c) => c.service === name).map((c) => c.data);

  await page.click("#fab");
  await page.click('.sheet [data-kind="charge"]');
  await page.click('.sheet [data-seg="location"] [data-v="home"]');
  await page.fill("#f_qty", "12");
  await page.click('.sheet [data-icon="mum"]');
  ok((await page.inputValue("#f_qty")) === "12", "choosing an icon keeps what was typed");
  if (OUT) await page.screenshot({ path: path.join(OUT, "charge-icon-form.png") });
  await page.click("#save");
  await wait(900);
  ok(sent("add_charge")[0]?.icon === "mum", `the icon is sent (${JSON.stringify(sent("add_charge")[0])})`);

  await page.locator('#tabs [data-tab="log"]').dispatchEvent("click");
  await wait(500);
  const row = page.locator("button.row", { hasText: "12" }).filter({ hasText: "👩" }).first();
  ok((await row.count()) === 1, "the history shows it");
  await row.click();
  await page.click("#edit");
  ok((await page.locator('.sheet [data-icon="mum"].on').count()) === 1, "changing the charge starts from it");
  await page.click('.sheet [data-icon=""]');
  await page.click("#save");
  await wait(900);
  const change = sent("update_entry")[0];
  ok(change && change.icon === null, `"automatic" takes it away (${JSON.stringify(change)})`);
  ok(errors.length === 0, `no errors (${errors.join("; ")})`);
  await context.close();
}
