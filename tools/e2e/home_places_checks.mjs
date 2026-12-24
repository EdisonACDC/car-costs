// 0.5.5b1: the price per kWh in a charge's form (it and the total follow each other, a price is
// never saved as the total, a very low total is asked about) and other home places with their own
// price. 390×844, light and dark. All the data is made up.
import path from "node:path";
import { LINK_CODE } from "./fake_ha.mjs";

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function open(browser, fake, scheme) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, colorScheme: scheme, locale: "it-IT" });
  await context.addInitScript(() => { try { localStorage.setItem("car_costs_welcome", "1"); } catch { /* none */ } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  await page.goto(`${fake.url}/car-costs#c=${LINK_CODE}`);
  await page.waitForSelector('#tabs [data-tab="log"], #install-go');
  if (await page.locator("#install-go").count()) await page.click("#install-go");
  await page.waitForSelector('#tabs [data-tab="log"]');
  return { context, page, errors };
}

export async function homePlacesChecks({ browser, fake, ok, OUT }) {
  for (const scheme of ["light", "dark"]) {
    console.log(`\n== Price per kWh and home places (0.5.5b1), ${scheme} ==`);
    fake.reset();
    const { context, page, errors } = await open(browser, fake, scheme);
    const sent = (name) => fake.calls.filter((c) => c.service === name).map((c) => c.data);

    await page.click("#fab");
    await page.click('.sheet [data-kind="charge"]');
    await page.click('.sheet [data-seg="location"] [data-v="public"]');
    await page.fill("#f_qty", "20");
    await page.fill("#f_unit", "0,45");
    ok((await page.inputValue("#f_total")) === "9.00", "20 kWh at 0.45: the total is 9.00");
    await page.fill("#f_qty", "10");
    ok((await page.inputValue("#f_total")) === "4.50", "the total follows the kWh");
    await page.fill("#f_total", "6");
    ok((await page.inputValue("#f_unit")) === "0.6", "a total typed shows its price per kWh");
    if (OUT) await page.screenshot({ path: path.join(OUT, `home-places-form-${scheme}.png`) });

    // next to nothing per kWh (and too big to be a price): asked, and nothing is saved on "no"
    await page.fill("#f_qty", "40");
    await page.fill("#f_total", "3");
    await page.click("#save");
    await page.waitForSelector("text=Il totale è molto basso");
    ok(true, "a very low total is asked about");
    await page.getByRole("button", { name: "Annulla" }).last().click();
    await wait(300);
    ok(sent("add_charge").length === 0, "not saved on cancel");
    await page.fill("#f_qty", "10");
    await page.fill("#f_unit", "0,45");
    await page.click("#save");
    await wait(900);
    const [saved] = sent("add_charge");
    ok(saved?.total_cost === 4.5 && !("unit" in saved), `the total is saved, never the price (${JSON.stringify(saved)})`);

    // 0.5.5b2: the price typed in the total's field (6.13 kWh, "0,35"): said at once, and put right
    await page.click("#fab");
    await page.click('.sheet [data-kind="charge"]');
    await page.click('.sheet [data-seg="location"] [data-v="home"]');
    await page.fill("#f_qty", "6.13");
    await page.fill("#f_total", "0,35");
    const fix = page.locator("#asPrice button");
    ok((await fix.count()) === 1 && (await fix.textContent()).includes("2,15"), "a price typed as the total is noticed while typing");
    if (OUT) await page.screenshot({ path: path.join(OUT, `home-places-as-price-${scheme}.png`) });
    await fix.click();
    ok((await page.inputValue("#f_total")) === "2.15" && (await page.inputValue("#f_unit")) === "0.35", "one tap: 2.15 total at 0.35");
    ok((await fix.count()) === 0, "the note goes away");
    await page.fill("#f_total", "0,35");
    await page.click("#save");
    await page.getByRole("button", { name: "Usa come prezzo" }).click();
    await wait(900);
    const fixed = sent("add_charge")[1];
    ok(fixed?.total_cost === 2.15, `saving offers the same: the total is saved (${fixed?.total_cost})`);
    await page.click("#fab");
    await page.click('.sheet [data-kind="charge"]');
    await page.click('.sheet [data-seg="location"] [data-v="home"]');
    await page.fill("#f_qty", "6.13");
    await page.fill("#f_total", "0,35");
    await page.click("#save");
    await page.getByRole("button", { name: "Tieni il totale" }).click();
    await wait(900);
    ok(sent("add_charge")[2]?.total_cost === 0.35, "and who really paid 0.35 can keep it");

    // a home place from the settings
    await page.locator("#tabs [data-tab=settings]").dispatchEvent("click");
    await wait(500);
    await page.locator('[data-foldgo="prices"]').dispatchEvent("click");
    await wait(500);
    await page.locator("#place-add").dispatchEvent("click");
    await page.fill("#p_name", "Casa mamma");
    await page.fill("#p_price", "0,21");
    await page.selectOption("#p_where", "car");
    await page.click("#place-save");
    await wait(900);
    const [made] = sent("set_home_place");
    ok(made?.name === "Casa mamma" && made.price === 0.21 && made.from_car === true, `the place is saved from the car (${JSON.stringify(made)})`);
    const box = page.locator("#homeplaces");
    ok((await box.textContent()).includes("Casa mamma"), "it is listed");
    if (OUT) await page.screenshot({ path: path.join(OUT, `home-places-list-${scheme}.png`) });
    await box.locator("[data-homeplace]").dispatchEvent("click");
    await page.fill("#p_price", "0,25");
    await page.click("#place-save");
    await wait(900);
    const change = sent("set_home_place")[1];
    ok(change?.price === 0.25 && change.place_id && !change.from_car, "a new price keeps the position");
    await box.locator("[data-homeplace]").dispatchEvent("click");
    await page.click("#place-delete");
    await page.getByRole("button", { name: "Elimina" }).last().click();
    await wait(900);
    ok(sent("delete_home_place").length === 1 && (await box.locator("[data-homeplace]").count()) === 0, "deleted");
    ok(errors.length === 0, `no errors (${errors.join("; ")})`);
    await context.close();
  }
}
