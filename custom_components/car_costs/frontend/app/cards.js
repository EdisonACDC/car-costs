/* Charging cards: the list in Settings and its form, the fields of a charge made with one, and the
 * statistics. Prices are only what the person entered; the preset is a starting point to change.
 * What a charge costs is worked out by Home Assistant: here it is only shown in advance. */

import { apiJson, LoginRequired } from "./auth.js?v=__VERSION__";
import { t, num, eur, symbol, monthLabel, todayIso } from "./i18n.js?v=__VERSION__";
import { $, esc, buzz, toast, openSheet, errorText, confirmDialog, parseNum } from "./ui.js?v=__VERSION__";

let ctx; // { state, relogin, refresh }
export function initCards(c) { ctx = c; }

export const CARD_KEYS = ["card", "card_network", "current", "duration_min", "penalty_per_min", "grace_min"];
const NUMBERS = ["monthly_fee", "price_ac", "price_dc", "roaming_ac", "roaming_dc", "penalty_ac", "grace_ac", "penalty_dc", "grace_dc"];
/** A card to start from: every value can be changed before and after saving. No blocking fee. */
const PRESET = { name: "ADAC e-Charge", network: "Aral pulse, bp pulse", monthly_fee: 0, price_ac: 0.55, price_dc: 0.55, roaming_ac: 0.75, roaming_dc: 0.75 };

const all = () => ctx.state.ov?.cards || [];
const perKwh = (p) => `${num(p, 3)} ${symbol()}/kWh`;
const netName = (n) => t(n === "own" ? "net_own" : "net_roaming");

// ------------------------------------------------------------------- prices
const words = (s) => ` ${(String(s).toLocaleLowerCase().match(/[\p{L}\p{N}]+/gu) || []).join(" ")} `;
export function isOwn(card, ...who) {
  const text = words(who.filter(Boolean).join(" "));
  return String(card.network || "").split(",").map(words).some((n) => n.trim() && text.includes(n));
}
export const cardPrice = (card, network, current) => {
  const head = network === "own" ? "price" : "roaming";
  return card[`${head}_${current}`] ?? card[`${head}_${current === "ac" ? "dc" : "ac"}`] ?? null;
};
export const stationKey = (name) => String(name || "").toLocaleLowerCase().split(/\s+/).filter(Boolean).join(" ").slice(0, 80);
/** [per minute, free minutes]: what is set for the station comes before the card's. */
function terms(ov, card, current, station) {
  const at = ov.station_penalties?.[stationKey(station)] || ov.station_penalties?.[stationKey(String(station || "").split(" · ")[0])];
  return [at?.per_min ?? card[`penalty_${current}`] ?? 0, at?.grace_min ?? card[`grace_${current}`] ?? 0];
}

// ------------------------------------------------- the fields of the charge form
export function cardFields(ov, f) {
  const v = f.values, cards = (ov.cards || []).filter((c) => !c.off || c.id === v.card);   // a card switched off is not offered
  if (v.card && !cards.some((c) => c.id === v.card)) cards.push({ id: v.card, name: t("card_ended") });
  if (!cards.length) return "";
  const seg = (name, options) => `<div class="seg" data-seg="${name}">${options.map(([id, label]) => `<button type="button" data-v="${id}">${esc(label)}</button>`).join("")}</div>`;
  const input = (id, label) => `<div class="field" data-f="${id}"><label for="f_${id}">${esc(label)}</label>
    <input id="f_${id}" name="${id}" value="${esc(v[id] ?? "")}" inputmode="decimal" autocomplete="off"></div>`;
  return `<div class="field" data-f="card"><label for="f_card">${esc(t("card_used"))}</label>
    <select id="f_card"><option value="">${esc(t("card_nocard"))}</option>${cards.map((c) => `<option value="${esc(c.id)}" ${c.id === v.card ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select></div>
    ${v.card ? `${seg("card_network", [["own", t("net_own")], ["roaming", t("net_roaming")]])}
    ${seg("current", [["ac", "AC"], ["dc", "DC"]])}
    ${input("duration_min", t("card_minutes"))}
    <details class="override" ${v.penalty_per_min || v.grace_min ? "open" : ""}><summary>${esc(t("card_override"))}</summary>
      <div class="two">${input("penalty_per_min", `${symbol()} ${t("card_penalty_min")}`)}${input("grace_min", t("card_grace"))}</div></details>
    <div class="muted" id="cardLine"></div>` : ""}`;
}

/** Network and AC/DC are proposed from the station until chosen by hand. */
export function cardAuto(ov, f, root) {
  const v = f.values, card = (ov.cards || []).find((c) => c.id === v.card);
  const chosen = f.chosen || new Set();
  if (card) {
    const station = $("#f_station", root)?.value ?? v.station;
    if (!chosen.has("card_network")) v.card_network = isOwn(card, station, f.operator) ? "own" : "roaming";
    if (!chosen.has("current")) v.current = f.dc && !f.ac ? "dc" : "ac";
  }
  for (const name of ["card_network", "current"]) {
    root.querySelectorAll(`[data-seg="${name}"] button`).forEach((b) => b.classList.toggle("on", b.dataset.v === v[name]));
  }
}

/** Show what the charge costs with its card. {cost, blocked}, null without a price, false without a card. */
export function cardPreview(ov, f, root) {
  const v = f.values, line = $("#cardLine", root);
  const card = (ov.cards || []).find((c) => c.id === v.card);
  if (!card || !line) return false;
  const read = (id) => parseNum($(`#f_${id}`, root)?.value ?? v[id]);
  const price = cardPrice(card, v.card_network, v.current);
  if (price == null) { line.textContent = t("card_no_price"); return null; }
  const kwh = read("qty");
  if (!(kwh > 0)) { line.textContent = `${card.name}: ${perKwh(price)}`; return null; }
  const [perMin, grace] = terms(ov, card, v.current, $("#f_station", root)?.value);
  const own = (id, fallback) => (Number.isFinite(read(id)) ? read(id) : fallback);
  const rate = own("penalty_per_min", perMin), free = own("grace_min", grace), minutes = read("duration_min");
  const blocked = rate > 0 && minutes > free ? Math.round((minutes - free) * rate * 100) / 100 : 0;
  const cost = Math.round((kwh * price + blocked) * 100) / 100;
  line.textContent = t("card_cost_line", { name: card.name, kwh: num(kwh, 2), p: perKwh(price), cost: eur(cost, 2) })
    + (blocked ? ` ${t("card_blocked", { x: eur(blocked, 2) })}` : "");
  return { cost, blocked };
}

/** What to send of the card. On an edit only what was changed, so a corrected total stays. */
export function cardData(f, home) {
  const v = f.values, now = {};
  const on = !home && !!v.card;
  for (const k of CARD_KEYS) {
    if (!on) now[k] = null;
    else if (["duration_min", "penalty_per_min", "grace_min"].includes(k)) {
      const n = parseNum(v[k]);
      now[k] = Number.isFinite(n) && n >= 0 ? n : null;
    } else now[k] = v[k] || null;
  }
  if (f.mode !== "edit") return Object.fromEntries(Object.entries(now).filter(([, value]) => value != null));
  const before = f.before || {};
  if (!on) return before.card ? now : {};
  const same = (k) => String(now[k] ?? "") === String(before[k] ?? "");
  return Object.fromEntries(Object.entries(now).filter(([k]) => !same(k)));
}

/** "with this card you would have paid 12,56 € (+5,66 €)": what Home Assistant worked out. */
export function compareText(c) {
  const key = c.diff > 0.004 ? "compare_dearer" : c.diff < -0.004 ? "compare_cheaper" : "compare_same";
  return t(key, { name: c.name, total: eur(c.total, 2), diff: eur(Math.abs(c.diff), 2) });
}

export function cardRows(e) {
  const compare = e.compare && [t("compare_title"), compareText(e.compare)];
  if (!e.card) return compare ? [[t("card_used"), t("card_nocard")], compare] : [];
  return [
    [t("card_used"), [e.card_name || t("card_ended"), e.card_network && netName(e.card_network), (e.current || "").toUpperCase()].filter(Boolean).join(" · ")],
    e.duration_min != null && [t("card_minutes"), num(e.duration_min, 0)],
    e.penalty > 0 && [t("card_blocked_row"), eur(e.penalty, 2)],
    compare,
  ].filter(Boolean);
}

// ----------------------------------------------------------------- settings
const summary = (c) => {
  const pair = (head) => {
    const ac = c[`${head}_ac`], dc = c[`${head}_dc`];
    if (ac == null && dc == null) return "";
    return ac == null || dc == null || ac === dc ? num(ac ?? dc, 2) : `${num(ac, 2)}/${num(dc, 2)}`;
  };
  return [
    pair("price") && t("card_sum_own", { p: pair("price") }),
    pair("roaming") && t("card_sum_roam", { p: pair("roaming") }),
    c.monthly_fee > 0 ? t("card_sum_fee", { x: eur(c.monthly_fee, 2) }) : "",
  ].filter(Boolean).join(" · ");
};

export function cardsBox() {
  const write = ctx.state.perm === "edit";
  const rows = all().map((c) => `<div class="cardrow ${c.off ? "off" : ""}"><button class="row dev" ${write ? `data-card="${esc(c.id)}"` : "disabled"}><div class="m"><div class="t">💳 ${esc(c.name)}${c.default ? ` <small>★ ${esc(t("card_usual"))}</small>` : ""}${c.off ? ` <small>· ${esc(t("card_off"))}</small>` : ""}</div><small>${esc(summary(c))}</small></div>${write ? "<span>›</span>" : ""}</button>${write ? `<label class="switch" title="${esc(t("card_active"))}"><input type="checkbox" data-cardon="${esc(c.id)}" ${c.off ? "" : "checked"} aria-label="${esc(`${t("card_active")}: ${c.name}`)}"></label>` : ""}</div>`).join("");
  const preset = !all().some((c) => c.name === PRESET.name);
  return `<section class="group glass" id="cards"><h3>${esc(t("cards_title"))}</h3>
    ${rows ? `${rows}<div class="footnote">${esc(t("card_off_hint"))}</div>` : `<div class="footnote">${esc(t("cards_none"))}</div>`}
    ${write ? `<div class="cardbtns"><button class="chip" id="card-add">＋ ${esc(t("card_add"))}</button>${preset ? `<button class="chip" id="card-preset">${esc(t("card_preset", { name: PRESET.name }))}</button>` : ""}</div>` : ""}</section>`;
}

/** A tap in the settings. True when it was one of the cards'. */
export function tapCards(el) {
  if (el.matches("[data-cardon]")) { switchCard(el); return true; }
  if (el.closest(".switch")) return true;   // the label: the click on its box follows
  const row = el.closest("[data-card]");
  if (row) { openCard(all().find((c) => c.id === row.dataset.card)); return true; }
  if (el.closest("#card-add")) { openCard(null); return true; }
  if (el.closest("#card-preset")) { openCard(null, PRESET); return true; }
  return false;
}

async function service(name, data) {
  try {
    await apiJson(`/api/services/car_costs/${name}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config_entry_id: ctx.state.entry, ...data }),
    });
  } catch (e) {
    if (e instanceof LoginRequired) ctx.relogin(); else toast(t("save_error", { msg: errorText(e.message) }));
    return false;
  }
  return true;
}

async function switchCard(input) {
  buzz(5);
  input.disabled = true;
  const on = input.checked;
  if (await service("set_charge_card", { card_id: input.dataset.cardon, active: on })) toast(t("saved_toast"));
  else input.checked = !on;
  input.disabled = false;
  await ctx.refresh();
}

function openCard(card, preset = null) {
  buzz(5);
  const c = card || preset || {};
  const field = (id, label, value, mode = "decimal", type = "text") => `<div class="field" data-f="c_${id}"><label for="c_${id}">${esc(label)}</label>
    <input id="c_${id}" type="${type}" value="${esc(value ?? "")}" ${mode ? `inputmode="${mode}"` : ""} autocomplete="off"></div>`;
  const money = (id, label) => field(id, label, c[id]);
  const price = `${symbol()}/kWh`;
  const penalised = NUMBERS.slice(5).some((k) => c[k] > 0);
  const sheet = openSheet(`<h2>${esc(t(card ? "card_edit" : "card_new"))}</h2>
    <form class="form" id="cardform" novalidate>
      ${field("name", t("card_name"), c.name, "")}
      ${field("network", t("card_network"), c.network, "")}
      <div class="two">${money("price_ac", `${t("card_own_ac")} (${price})`)}${money("price_dc", `${t("card_own_dc")} (${price})`)}</div>
      <div class="two">${money("roaming_ac", `${t("card_roam_ac")} (${price})`)}${money("roaming_dc", `${t("card_roam_dc")} (${price})`)}</div>
      <div class="two">${money("monthly_fee", `${t("card_fee")} (${symbol()})`)}${field("since", t("card_since"), c.since || todayIso(), "", "date")}</div>
      <details class="override" ${penalised ? "open" : ""}><summary>${esc(t("card_penalties"))}</summary>
        <div class="two">${money("penalty_ac", `AC: ${symbol()} ${t("card_penalty_min")}`)}${money("grace_ac", `AC: ${t("card_grace")}`)}</div>
        <div class="two">${money("penalty_dc", `DC: ${symbol()} ${t("card_penalty_min")}`)}${money("grace_dc", `DC: ${t("card_grace")}`)}</div>
        <div class="hint">${esc(t("card_penalty_hint"))}</div></details>
      <label class="check"><input type="checkbox" id="c_active" ${card?.off ? "" : "checked"}><span>${esc(t("card_active"))}</span></label>
      <label class="check"><input type="checkbox" id="c_default" ${card?.default || (!card && !all().length) ? "checked" : ""}><span>${esc(t("card_default"))}</span></label>
      <div class="btns"><button class="btn" type="submit" id="card-save">${esc(t("save"))}</button></div>
      ${card ? `<div class="btns"><button class="btn danger" type="button" id="card-delete">🗑️ ${esc(t("delete"))}</button></div>` : ""}
    </form>`);
  const value = (id) => $(`#c_${id}`, sheet.el).value.trim();
  const done = async () => { buzz([12, 40, 12]); sheet.close(); toast(t("saved_toast")); await ctx.refresh(); };
  $("#cardform", sheet.el).onsubmit = async (e) => {
    e.preventDefault();
    const bad = NUMBERS.filter((k) => value(k) && !(parseNum(value(k)) >= 0));
    if (!value("name")) bad.push("name");
    sheet.el.querySelectorAll(".field").forEach((el) => el.classList.toggle("bad", bad.includes(el.dataset.f.slice(2))));
    if (bad.length) { buzz([20, 30, 20]); toast(t("err_required")); return; }
    const data = { name: value("name"), network: value("network"), default: $("#c_default", sheet.el).checked, active: $("#c_active", sheet.el).checked };
    for (const k of NUMBERS) data[k] = value(k) ? parseNum(value(k)) : null;
    if (value("since")) data.since = value("since");
    if (card) data.card_id = card.id;
    if (await service("set_charge_card", data)) await done();
  };
  const del = $("#card-delete", sheet.el);
  if (del) del.onclick = async () => {
    if (!(await confirmDialog({ title: t("card_delete_q"), text: t("card_delete_text"), ok: t("delete") }))) return;
    if (await service("delete_charge_card", { card_id: card.id })) await done();
  };
}

// --------------------------------------------------------------- statistics
/** Per month and card: kWh, what was paid with the fee, per kWh and per 100 electric km. */
export function cardStats(ov, months, rows) {
  const from = months.length ? months[0].month : "";
  const shown = rows.filter((r) => r.month >= from);
  if (!shown.length) return "";
  const consumption = ov.summary.electric_consumption ?? ov.ev_consumption;
  const line = (name, r) => {
    const total = r.cost + r.fee, avg = r.kwh > 0 ? total / r.kwh : null;
    const detail = [
      `${num(r.kwh, 1)} kWh`,
      r.fee > 0 ? t("card_stat_fee", { x: eur(r.fee, 2) }) : "",
      avg != null ? perKwh(avg) : "",
      avg != null && consumption > 0 ? t("card_per100", { x: eur(avg * consumption, 2) }) : "",
    ].filter(Boolean).join(" · ");
    return `<div class="cardstat"><div><b>${esc(name)}</b><b>${esc(eur(total, 2))}</b></div><small>${esc(detail)}</small></div>`;
  };
  const totals = new Map();
  for (const r of shown) {
    if (!totals.has(r.card)) totals.set(r.card, { name: r.name, kwh: 0, cost: 0, fee: 0 });
    const sum = totals.get(r.card);
    sum.kwh += r.kwh; sum.cost += r.cost; sum.fee += r.fee;
  }
  const byMonth = [...new Set(shown.map((r) => r.month))].sort().reverse();
  return `<section class="chart glass" id="cardstats"><div class="lbl">${esc(t("cards_title"))}</div>
    ${[...totals.values()].map((r) => line(r.name, r)).join("")}
    ${byMonth.length > 1 ? byMonth.map((m) => `<div class="lbl monthlbl">${esc(monthLabel(m))}</div>${shown.filter((r) => r.month === m).map((r) => line(r.name, r)).join("")}`).join("") : ""}</section>`;
}
