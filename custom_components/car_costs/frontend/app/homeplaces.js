/* Other places that count as home, each with its own price: the list in Settings and its
 * form. A charge the car is seen doing there takes that price. The positions stay in Home
 * Assistant: the app gets names and prices only. */

import { apiJson, LoginRequired } from "./auth.js?v=__VERSION__";
import { t, num, symbol, dateLabel } from "./i18n.js?v=__VERSION__";
import { $, esc, buzz, toast, openSheet, errorText, confirmDialog, parseNum } from "./ui.js?v=__VERSION__";

let ctx; // { state, relogin, refresh }
export function initHomePlaces(c) { ctx = c; }

const all = () => ctx.state.ov?.home_places || [];
const price = (p) => `${num(p, 3)} ${symbol()}/kWh`;

export function homePlacesBox() {
  const write = ctx.state.perm === "edit";
  const rows = all().map((p) => `<button class="row dev" ${write ? `data-homeplace="${esc(p.id)}"` : "disabled"}><div class="m"><div class="t">🏠 ${esc(p.name)}</div><small>${esc(price(p.price))}</small></div></button>`).join("");
  return `<section class="group glass" id="homeplaces"><h3>${esc(t("hp_title"))}</h3>
    ${rows}<div class="footnote">${esc(t("hp_note"))}</div>
    ${write ? `<div class="cardbtns"><button class="chip" id="place-add">＋ ${esc(t("hp_add"))}</button></div>` : ""}</section>`;
}

/** A tap in the settings. True when it was one of the places'. */
export function tapHomePlaces(el) {
  const row = el.closest("[data-homeplace]");
  if (row) { openPlace(all().find((p) => p.id === row.dataset.homeplace)); return true; }
  if (el.closest("#place-add")) { openPlace(null); return true; }
  return false;
}

async function service(name, data) {
  try {
    return (await apiJson(`/api/services/car_costs/${name}${name === "set_home_place" ? "?return_response" : ""}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config_entry_id: ctx.state.entry, ...data }),
    })) || true;
  } catch (e) {
    if (e instanceof LoginRequired) ctx.relogin(); else toast(t("save_error", { msg: errorText(e.message) }));
    return false;
  }
}

function openPlace(place) {
  buzz(5);
  const ov = ctx.state.ov;
  // where it is: kept as it is, where the car is now, a zone, or where a charge was made
  const where = [
    ...(place ? [["", t("hp_keep")]] : []),
    ...(ov.car_position ? [["car", `🚗 ${t("hp_car")}`]] : []),
    ...(ov.zones || []).map((z) => [z.id, `📍 ${z.name}`]),
    ...(ov.entries || []).filter((e) => e.kind === "charge" && e.location !== "home" && e.latitude != null).slice(0, 20)
      .map((e) => [`entry:${e.id}`, `🔌 ${[dateLabel(e.date), e.station, `${num(e.kwh, 1)} kWh`].filter(Boolean).join(" · ")}`]),
  ];
  const sheet = openSheet(`<h2>${esc(t(place ? "hp_edit" : "hp_new"))}</h2>
    <form class="form" id="placeform" novalidate>
      <div class="field" data-f="p_name"><label for="p_name">${esc(t("hp_name"))}</label>
        <input id="p_name" type="text" maxlength="40" value="${esc(place?.name ?? "")}" autocomplete="off"></div>
      <div class="field" data-f="p_price"><label for="p_price">${esc(`${symbol()}/kWh`)}</label>
        <input id="p_price" type="text" inputmode="decimal" value="${esc(place?.price ?? "")}" autocomplete="off"></div>
      <div class="field" data-f="p_where"><label for="p_where">${esc(t("hp_where"))}</label>
        <select id="p_where">${where.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")}</select>
        ${where.length ? "" : `<div class="hint">${esc(t("hp_nowhere"))}</div>`}</div>
      <div class="btns"><button class="btn" type="submit" id="place-save">${esc(t("save"))}</button></div>
      ${place ? `<div class="btns"><button class="btn danger" type="button" id="place-delete">🗑️ ${esc(t("delete"))}</button></div>` : ""}
    </form>`);
  const done = async () => { buzz([12, 40, 12]); sheet.close(); toast(t("saved_toast")); await ctx.refresh(); };
  $("#placeform", sheet.el).onsubmit = async (e) => {
    e.preventDefault();
    const name = $("#p_name", sheet.el).value.trim();
    const cost = parseNum($("#p_price", sheet.el).value);
    const from = $("#p_where", sheet.el).value;
    const bad = [!name && "p_name", !(cost >= 0) && "p_price", !place && !from && "p_where"].filter(Boolean);
    sheet.el.querySelectorAll(".field").forEach((el) => el.classList.toggle("bad", bad.includes(el.dataset.f)));
    if (bad.length) { buzz([20, 30, 20]); toast(t("err_required")); return; }
    const data = { name, price: cost };
    if (place) data.place_id = place.id;
    if (from === "car") data.from_car = true;
    else if (from.startsWith("entry:")) data.from_entry = from.slice(6);
    else if (from) data.zone = from;
    const saved = await service("set_home_place", data);
    if (!saved) return;
    await done();
    const { past, place: made } = saved.service_response || {};
    if (past > 0 && await confirmDialog({ title: t("hp_past_q", { n: past }), text: t("hp_past_t"), ok: t("hp_past_ok") })) {
      if (await service("mark_home_charges", { place_id: made.id })) await done();
    }
  };
  const del = $("#place-delete", sheet.el);
  if (del) del.onclick = async () => {
    if (!(await confirmDialog({ title: t("hp_delete_q"), text: t("hp_delete_text"), ok: t("delete") }))) return;
    if (await service("delete_home_place", { place_id: place.id })) await done();
  };
}
