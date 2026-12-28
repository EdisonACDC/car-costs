/* Car Costs web app: Overview, Car, Log, Map, Charts, Settings (+ the "＋" sheet in forms.js). */

import { icon, gearButton } from "./icons.js?v=__VERSION__";
import * as auth from "./auth.js?v=__VERSION__";
import { LoginRequired, Unreachable, ApiError } from "./auth.js?v=__VERSION__";
import {
  t, days, num, eur, signedEur, pct, dateLabel, relativeDay, monthLabel, parseDay, isoDay,
  lang, LANGS, LANG_NAMES, setLanguage, languagePreference, setHaLanguage, knowsHaLanguage, setCurrency,
} from "./i18n.js?v=__VERSION__";
import { barsChart, stackChart, lineChart, donut } from "./charts.js?v=__VERSION__";
import { $, $$, esc, buzz, toast, loadThumbs, confirmDialog, errorText, watchSettings } from "./ui.js?v=__VERSION__";
import { phoneBox, mountPhones, maybeWelcome } from "./phones.js?v=__VERSION__";
import { alertsBox, mountAlerts } from "./alerts.js?v=__VERSION__";
import { keysBox, mountKeys, typingKey } from "./keys.js?v=__VERSION__";
import { initForms, openAdd, openDetail, openAt, askWhere, entryAction, settleDouble, openShared, CHARGE_ICONS } from "./forms.js?v=__VERSION__";
import { initCar, carHtml, mountCar, leaveCar } from "./car.js?v=__VERSION__";
import { APP_VERSION, startUpdates, checkVersion, isStarting, showNews } from "./update.js?v=__VERSION__";
import { initCards, cardsBox, tapCards, cardStats } from "./cards.js?v=__VERSION__";
import { initHomePlaces, homePlacesBox, tapHomePlaces } from "./homeplaces.js?v=__VERSION__";
import { initMap, mapHtml, mountMap, setCenter, staleMap, putOnMap, savePlace, sourcesHtml } from "./map.js?v=__VERSION__";
import { initQr, lookArrival, scanFromNotice, qrBox, tapQr, changeQr, drawBanner } from "./qr.js?v=__VERSION__";

{ const th = new URLSearchParams(location.search).get("theme"); if (th) document.documentElement.dataset.theme = th; }
const CACHE_KEY = "car_costs_cache";
const ENTRY_KEY = "car_costs_entry";
const RING = 2 * Math.PI * 56;

const START_KEY = "car_costs_start";      // first page: car (default) | overview | map | last
const LAST_TAB_KEY = "car_costs_last_tab";
const keep = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { /* blocked */ } return null; };
const TABS = ["car", "overview", "log", "map", "charts", "settings"];

/** The page the app opens on (beta 10): the car, unless chosen otherwise on this phone. A notice
 * (receipt, entry to confirm, QR) opens on the spending as before; without a car, the spending too. */
function startTab() {
  const q = new URLSearchParams(location.search);
  if (q.get("receipt") || q.get("add") || q.get("scan") || q.get("share")) return "overview";
  const chosen = keep(START_KEY) || "car";
  const tab = chosen === "last" ? keep(LAST_TAB_KEY) || "car" : chosen;
  return TABS.includes(tab) ? tab : "car";
}

const state = {
  entry: new URLSearchParams(location.search).get("entry") || localStorage.getItem(ENTRY_KEY) || "",
  cars: [], ov: null, hist: null,
  tab: startTab(), filter: "all", q: "", range: 12,
  offline: false, perm: "edit",
  receipt: new URLSearchParams(location.search).get("receipt") || "",   // opened from the "charge finished" notice
  add: new URLSearchParams(location.search).get("add") === "charge",    // from "I saw a charge: enter the receipt"
  scan: new URLSearchParams(location.search).get("scan") === "1",       // from "Are you at the station? Scan the QR"
  share: new URLSearchParams(location.search).get("share") === "1",     // a receipt shared from the mail app (0.5 rc 2)
  arrival: null,                                                        // the charging station the car is at (qr.js)
};
const root = $("#app");
let loading = false;
let emptySince = 0;

document.documentElement.dataset.version = APP_VERSION;

/** Home Assistant's language arrived (or changed): redraw what is on screen, without reloading. */
function speak(language) {
  if (!setHaLanguage(language)) return;
  labelTabs();
  if (state.ov) render();
  else if ($("#ask")) showRequest();
}
// The panel calls this when the user's profile language changes.
if (auth.EMBEDDED) window.__carCostsLanguage = speak;

// ---------------------------------------------------------------- screens
function setScreen(html) { leaveCar(); root.innerHTML = html; $("#tabs").hidden = true; $("#arrival")?.setAttribute("hidden", ""); }

const isIOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
// index.html has no manifest: Safari reads it while loading, so it can not be taken out later. Only
// the other browsers get it (iPhone then adds the Home Screen icon from the address of the page).
if (!isIOS() && !document.querySelector('link[rel="manifest"]')) {
  const link = document.createElement("link");
  link.rel = "manifest"; link.href = "manifest.webmanifest";
  document.head.append(link);
}
const standalone = () => navigator.standalone === true || matchMedia("(display-mode: standalone)").matches;
let installPrompt = null;
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); installPrompt = e; $("#install-btn")?.removeAttribute("hidden"); });

const deviceName = () => (/iPad/.test(navigator.userAgent) ? "iPad" : isIOS() ? "iPhone" : /Android/.test(navigator.userAgent) ? "Android" : t("req_phone"));
let waitId = 0;

/** No access yet: ask for it by name; an administrator confirms in Home Assistant. */
function showRequest(reason = "") {
  waitId++;
  const msg = { rejected: "req_rejected", expired: "req_expired", off: "req_off", many: "req_many", error: "req_error" }[reason] || "req_text";
  setScreen(`<div class="center"><div class="logo">🚙</div><h1>${esc(t("req_title"))}</h1><p>${esc(t(msg))}</p>
    <form class="paste" id="ask"><input id="who" type="text" maxlength="40" autocomplete="off" value="${esc(deviceName())}" aria-label="${esc(t("req_name"))}">
    <button class="btn" type="submit">${esc(reason && reason !== "off" ? t("req_retry") : t("req_go"))}</button></form>
    <button class="btn ghost" id="other">${esc(t("req_other"))}</button></div>`);
  $("#ask").onsubmit = (e) => { e.preventDefault(); askAccess($("#who").value.trim() || deviceName()); };
  $("#other").onclick = () => showLink();
  hideSplash();
}
async function askAccess(name) {
  let r;
  try { r = await auth.requestAccess(name); }
  catch (e) {
    if (e instanceof Unreachable) return showMessage(esc(t("unreachable")), () => askAccess(name));
    return showRequest(e.status === 429 ? "many" : "error");
  }
  return showWaiting(r);
}
/** "Confirm on Home Assistant's phone – code 4821": look every 3 seconds. */
function showWaiting(r) {
  const mine = ++waitId;
  setScreen(`<div class="center"><div class="logo">🚙</div><h1>${esc(t("req_wait_title"))}</h1><p>${esc(t("req_wait"))}</p>
    <div class="codebox" aria-label="${esc(t("req_code"))}">${esc(r.code)}</div><div class="spin" aria-hidden="true"></div>
    <button class="btn ghost" id="cancel-req">${esc(t("req_cancel"))}</button></div>`);
  $("#cancel-req").onclick = () => { waitId++; auth.cancelRequest(r.id); showRequest(); };
  hideSplash();
  const look = async () => {
    if (mine !== waitId) return;
    let s;
    try { s = await auth.checkRequest(r.id); } catch { return setTimeout(look, 3000); }   // no network yet: keep trying
    if (mine !== waitId) return;
    if (s.status === "pending") return setTimeout(look, 3000);
    if (s.status === "approved") {
      state.cars = []; state.ov = null; state.hist = null; localStorage.removeItem(CACHE_KEY);
      return !standalone() && !isIOS() ? showInstall(begin) : begin();
    }
    return showRequest(s.status);
  };
  setTimeout(look, 1500);
}

/** The other way: scan the QR with a link, or paste it. */
function showLink(reason = "") {
  const msg = reason === "bad" ? t("link_bad") : reason === "off" ? t("link_off") : t("link_text");
  setScreen(`<div class="center"><div class="logo">🚙</div><h1>${esc(t("link_title"))}</h1><p>${esc(msg)}</p>
    <form class="paste" id="paste"><input id="pasted" type="text" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="${esc(t("link_paste"))}" aria-label="${esc(t("link_paste"))}">
    <button class="btn" type="submit">${esc(t("link_go"))}</button></form></div>`);
  $("#paste").onsubmit = (e) => {
    e.preventDefault();
    const code = auth.linkFrom($("#pasted").value);
    if (code) openLink(code); else showLink("bad");
  };
  hideSplash();
}
/** How to put the app on the Home Screen. On iPhone this is where the link waits (it is in the address). */
function showInstall(onContinue, withOther = false) {
  setScreen(`<div class="center"><div class="logo">📲</div><h1>${esc(t("install_title"))}</h1>
    <p>${esc(isIOS() ? t("install_ios") : t("install_android"))}</p>
    ${!isIOS() ? `<button class="btn" id="install-btn" ${installPrompt ? "" : "hidden"}>${esc(t("install_btn"))}</button>` : ""}
    ${onContinue ? `<button class="btn ghost" id="install-go">${esc(t("install_continue"))}</button>` : ""}
    ${withOther ? `<button class="btn ghost" id="other">${esc(t("req_other"))}</button>` : ""}</div>`);
  const other = $("#other");
  if (other) other.onclick = () => showLink();
  const b = $("#install-btn");
  if (b) b.onclick = () => installPrompt?.prompt();
  const go = $("#install-go");
  if (go) go.onclick = onContinue;
  hideSplash();
}
/** The phone opened a link: trade it for this phone's own token (never a Home Assistant login). */
async function openLink(code) {
  if (isIOS() && !standalone()) {
    // The Home Screen app has its own storage, so the link is of no use in Safari. It is never kept in
    // the address either: the icon remembers the address it was made from, forever. The icon asks
    // for access (or takes the pasted link).
    auth.forgetLinkInUrl();
    return showInstall(null, true);
  }
  setScreen(`<div class="center"><div class="logo">🚙</div><p>${esc(t("link_wait"))}</p></div>`);
  hideSplash();
  try { await auth.activate(code); }
  catch (e) {
    if (e instanceof Unreachable) return showMessage(esc(t("unreachable")), () => openLink(code));
    auth.forgetLinkInUrl();
    if (auth.hasTokens()) return begin();   // this phone is linked already: a stale link changes nothing
    return showLink("bad");
  }
  auth.forgetLinkInUrl();
  state.cars = []; state.ov = null; state.hist = null;
  localStorage.removeItem(CACHE_KEY);
  if (!standalone() && !isIOS()) return showInstall(begin);
  return begin();
}
function showWelcome() {
  if (!auth.EMBEDDED) return showMessage(esc(t("no_cars")), true);   // a phone: nothing was shared with it
  setScreen(`<div class="center"><div class="logo">🚙</div><h1>${esc(t("welcome_title"))}</h1><p>${esc(t("welcome_text"))}</p>
    <a class="btn" href="${auth.BASE}/config/integrations/dashboard/add?domain=car_costs" target="_top">${esc(t("welcome_btn"))}</a></div>`);
  hideSplash();
}
function showMessage(text, retry) {
  setScreen(`<div class="center"><div class="logo">🚙</div><p>${text}</p>${retry ? `<button class="btn" id="retry">${esc(t("retry"))}</button>` : ""}</div>`);
  if (retry) $("#retry").onclick = typeof retry === "function" ? retry : start;
  hideSplash();
}
function skeleton() {
  root.innerHTML = `<div class="skeleton"><div class="sk" style="height:44px;width:60%;margin:8px 4px 18px"></div>
    <div class="sk" style="height:172px"></div><div class="sk" style="height:140px;margin-top:14px"></div>
    <div class="grid"><div class="sk" style="height:92px"></div><div class="sk" style="height:92px"></div><div class="sk" style="height:92px"></div><div class="sk" style="height:92px"></div></div></div>`;
}
function hideSplash() {
  const s = $("#splash");
  if (!s) return;
  s.classList.add("out");
  setTimeout(() => s.remove(), 500);
}

// ------------------------------------------------------------------- data
const q = () => new URLSearchParams({ config_entry_id: state.entry });

async function fetchAll() {
  const me = await auth.me();
  state.perm = me.permission || "view";
  if (!auth.EMBEDDED) setHaLanguage(me.language);
  // asked every time: a car removed or created again is followed, without reinstalling anything
  const cars = await auth.apiJson("/api/car_costs/cars");
  if (!cars.length) {
    if (state.ov && Date.now() - (emptySince ||= Date.now()) < 60000) throw new Unreachable();   // still loading after a restart
    state.cars = [];
    throw new ApiError("none", 404, {});
  }
  emptySince = 0;
  state.cars = cars;
  if (!state.cars.some((c) => c.config_entry_id === state.entry)) state.entry = state.cars[0].config_entry_id;
  const [ov, hist] = await Promise.all([
    auth.apiJson(`/api/car_costs/overview?${q()}&limit=200`),
    auth.apiJson(`/api/car_costs/history?${q()}&months=0`),
  ]);
  if (!auth.EMBEDDED) setHaLanguage(ov.language);
  state.ov = ov; state.hist = hist; state.offline = false;
  localStorage.setItem(ENTRY_KEY, state.entry);
  try { localStorage.setItem(CACHE_KEY, JSON.stringify({ cars: state.cars, entry: state.entry, ov, hist, perm: state.perm, at: Date.now() })); } catch { /* quota */ }
}

function loadCache() {
  try {
    const c = JSON.parse(localStorage.getItem(CACHE_KEY) || "null");
    if (!c || (state.entry && c.entry !== state.entry && state.cars.length)) return false;
    Object.assign(state, { cars: c.cars, entry: c.entry, ov: c.ov, hist: c.hist, perm: c.perm || "view", offline: true });
    return true;
  } catch { return false; }
}

/** Reload data and redraw. Returns true when fresh data arrived. */
async function refresh({ quiet = false } = {}) {
  if (loading) return false;
  loading = true;
  try {
    await fetchAll();
    render();
    maybeWelcome();
    showReceipt();
    showNews();
    if (state.scan) { state.scan = false; scanFromNotice(); } else lookArrival();
    return true;
  } catch (e) {
    if (e instanceof LoginRequired) { localStorage.removeItem(CACHE_KEY); state.ov = null; showRequest("off"); return false; }
    if (e instanceof ApiError && e.message === "none") { showWelcome(); return false; }
    // no answer, or Home Assistant still starting (its addresses are not there yet): not an error
    if (e instanceof Unreachable || e instanceof TypeError || (e instanceof ApiError && (e.status === 404 || e.status >= 500))) {
      if (state.ov || loadCache()) { state.offline = !isStarting(); render(); }
      else showMessage(esc(t(navigator.onLine ? "ha_restarting" : "unreachable")), true);
      checkVersion();
      return false;
    }
    if (!quiet) toast(e.message);
    return false;
  } finally { loading = false; }
}
const relogin = () => { showRequest("off"); };
initForms({ state, refresh, relogin, putOnMap, savePlace });
initCards({ state, relogin, refresh });
initHomePlaces({ state, relogin, refresh });
initCar({ state, relogin, go: (tab, options) => go(tab, options) });
initMap({ state, relogin, refresh, record: (entry) => openAt(entry), go: (tab) => go(tab), askWhere });
initQr({ state, relogin, refresh });
watchSettings();  // 051b2: the lists and sliders of Settings in glass

/** The "charge finished" notice: show that entry, ready for its receipt. */
function showReceipt() {
  if (state.add && state.ov) { state.add = false; if (state.perm !== "view") openAdd(); }
  if (state.share && state.ov) { state.share = false; if (state.perm !== "view") openShared(); }
  if (!state.receipt || !state.ov) return;
  const m = movements().find((x) => x.id === state.receipt);
  state.receipt = "";
  if (m) openDetail(m);
}
// The panel calls this when the notice is opened while the app is already there.
if (auth.EMBEDDED) {
  window.__carCostsOpen = (id) => {
    if (id === "scan") { if (state.ov) scanFromNotice(); else state.scan = true; return; }
    if (id === "add") state.add = true; else state.receipt = id;
    refresh({ quiet: true }).then((ok) => ok || showReceipt());
  };
}

// ------------------------------------------------------------------ model
function movements() {
  const items = state.ov.entries.map((e) => ({
    id: e.id, kind: e.kind, home: e.location === "home", place: e.place, date: e.date, created: e.created || "", cost: e.unpriced ? 0 : e.total_cost, unpriced: !!e.unpriced,
    station: e.station, liters: e.liters, kwh: e.kwh, hasImage: e.has_image, entry: e,
  }));
  const meter = (state.hist.home_daily || []).map((h) => ({
    id: `meter-${h.date}`, kind: "charge", home: true, meter: true, date: h.date, created: "", cost: h.cost, kwh: h.kwh,
  }));
  return [...items, ...meter].sort((a, b) => b.date.localeCompare(a.date) || b.created.localeCompare(a.created));
}

function rowHtml(m, { actions = false } = {}) {
  const refuel = m.kind === "refuel";
  const title = refuel ? m.station || t("refuel") : m.home ? m.place || t("charge_home") : m.station || t("charge");
  const qty = refuel ? m.liters : m.kwh;
  const per = m.unpriced ? t("no_cost") : `${eur(m.cost / qty, 3)}/${refuel ? "L" : "kWh"}`;
  const unit = qty ? `${num(qty, 1)} ${refuel ? "L" : "kWh"} · ${per}` : "";
  const sub = [relativeDay(m.date), unit, m.meter ? t("from_meter") : ""].filter(Boolean).join(" · ");
  const wait = m.entry?.confirm ? `<span class="waitbadge">${esc(t("to_confirm"))}</span>`
    : m.entry?.check === "small" ? `<span class="waitbadge check">${esc(t("to_check"))}</span>`
    : m.entry?.odd_price ? `<span class="waitbadge check">${esc(t("odd_price"))}</span>` : "";
  const mine = refuel ? undefined : CHARGE_ICONS[m.entry?.icon];
  const icon = refuel ? "⛽" : mine || (m.home ? "🏠" : "🔌");
  const lead = m.hasImage ? `<div class="thumb" data-img="${esc(m.id)}">🧾</div>` : `<div class="badge">${icon}</div>`;
  const body = `${lead}<div class="m"><div class="t">${mine && m.hasImage ? `${mine} ` : ""}${esc(title)}</div><div class="d">${wait}${esc(sub)}</div></div><div class="p">${m.unpriced ? "—" : eur(m.cost, 2)}</div>`;
  if (m.meter) return `<div class="row">${body}</div>`;
  const row = `<button class="row" data-open="${esc(m.id)}">${body}</button>`;
  if (!(actions && m.entry.confirm && state.perm === "edit")) return row;
  const button = (action, label, cls) => `<button class="btn ${cls}" data-act="${action}" data-id="${esc(m.id)}">${esc(t(label))}</button>`;
  return `<div class="waiting">${row}<div class="waitbar">${button("confirm", "confirm_btn", "")}${button("edit", "edit", "ghost")}${button("delete", "delete", "ghost")}</div></div>`;
}

// ------------------------------------------------------------- overview tab
/** "VW Passat B8" -> "Passat", "Kodiaq iV" -> "Kodiaq" */
function shortName(name) {
  const w = String(name).split(" ");
  if (w.length > 1 && w[0].length <= 3) w.shift();
  return w[0];
}

function breakEvenText(s) {
  if (s.account_check?.length) return t("account_check");
  if (s.investment > 0 && s.total_savings >= s.investment) return t("breakeven_reached");
  if (!s.break_even_date) return t("breakeven_unknown");
  const d = parseDay(s.break_even_date);
  const far = (d - new Date()) / 86400000 > 365;
  return t("breakeven", { when: far ? d.getFullYear() : dateLabel(s.break_even_date) });
}

/** Money spent against what the km really used, and what is still in the tank and the battery. */
function realHtml(s) {
  const measured = (b) => b === "level" || b === "full";
  if (!s.fuel_liters && !s.electricity_kwh && s.tank_liters == null && s.battery_kwh == null) return "";
  const row = (id, label, value) => `<div id="${id}"><span>${esc(label)}</span><span>${esc(value)}</span></div>`;
  const stored = (amount, value) => [amount, value != null ? eur(value) : ""].filter(Boolean).join(" · ");
  /** Where the number of one kind of energy comes from. */
  const origin = (kind, unit, used, basis, since, before, km, how, note = "") => {
    if (!used && !measured(basis)) return "";
    const lines = [`${num(used, 1)} ${unit} · ${measured(basis) ? t(basis === "level" ? `from_${kind}_level` : "from_hand") : t("from_assumed")}${basis === "level" && since ? ` · ${t("from_since", { date: dateLabel(since) })}` : ""}`];
    // the tank says apart what was estimated before its first reading and what was measured after
    if (kind === "tank" && basis === "level" && before != null && how && since) {
      lines.splice(0, 1, t("from_tank_split", { before: num(before, 1), how: t(`from_how_${how}`), date: dateLabel(since), after: num(Math.max(0, used - before), 1) }));
    } else if (before != null && how) lines.push(`${t("from_before", { km: num(km, 0), amount: `${num(before, 1)} ${unit}` })}: ${t(`from_${how}`)}${how === "board" ? note : ""}`);
    return `<div class="origin" id="origin-${kind}"><b>${esc(t(`legend_${kind === "tank" ? "fuel" : "power"}`))}</b>${lines.map((l) => `<span>${esc(l)}</span>`).join("")}</div>`;
  };
  const delivered = [s.tank_delivered_l >= 0.5 ? `${num(s.tank_delivered_l, 0)} L` : "", s.battery_delivered_kwh >= 0.5 ? `${num(s.battery_delivered_kwh, 1)} kWh` : ""].filter(Boolean).join(" · ");
  const fuel = state.ov.vehicle_type === "electric" ? "" : origin("tank", "L", s.fuel_used_l, s.fuel_basis, s.fuel_since, s.fuel_before_l, s.fuel_before_km, s.fuel_before_basis, s.fuel_board ? ` (${num(s.fuel_board, 1)} L/100 km${s.fuel_board_trips ? `, ${t("from_trips")}` : ""})` : "");
  const power = state.ov.vehicle_type === "combustion" ? "" : origin("battery", "kWh", s.electricity_used_kwh, s.electricity_basis, s.electricity_since, s.electricity_before_kwh, s.electricity_before_km, s.electricity_before_basis);
  const check = s.account_check?.length ? `<div class="note warn" id="r-check">⚠️ ${esc(t("account_check"))}. ${esc(t("account_check_note"))}</div>` : "";
  const loose = s.fuel_unassigned_l >= 1 ? `<p class="muted" id="r-unassigned">${esc(t("fuel_unassigned", { l: num(s.fuel_unassigned_l, 0) }))}</p>` : "";
  return `<section class="real glass" id="realcost">${check}<div class="kv">
      ${row("r-spent", t("real_spent"), eur(s.energy_cost, 2))}
      ${s.tank_liters != null ? row("r-tank", `− ${t("real_tank")}`, stored(`≈ ${num(s.tank_liters, 0)} L`, s.tank_value)) : ""}
      ${s.battery_kwh != null ? row("r-battery", `− ${t("real_battery")}`, stored(`${num(s.battery_kwh, 1)} kWh`, s.battery_value)) : ""}
      ${row("r-real", `= ${t("real_cost")}`, eur(s.real_cost, 2))}
      ${delivered ? row("r-delivered", t("real_delivered"), delivered) : ""}
    </div>${loose}${fuel}${power}</section>`;
}

/** How the car is paid: own money so far, the instalments, what is still to come. */
function paymentHtml(ov) {
  const p = ov.payment;
  if (!p) return "";
  const s = ov.summary, money = (v) => eur(v, 2);
  const month = (iso) => `${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
  const left = [
    p.remaining_rates > 0 ? t("pay_rates_left", { amount: money(p.remaining_rates) }) : "",
    p.balloon > 0 && !p.balloon_paid ? t("pay_balloon_left", { amount: money(p.balloon_own), date: month(p.balloon_date) }) : "",
  ].filter(Boolean).join(" + ");
  const line = (id, text) => `<p id="${id}">${esc(text)}</p>`;
  const wrong = Object.entries(p.mismatch || {}).map(([k, v]) => `<div class="note warn">${esc(k === "total"
    ? t("pay_wrong_total", { paid: money(v.paid), price: money(v.price) })
    : t("pay_wrong_old", { covered: money(v.covered), sale: money(v.sale) }))}</div>`).join("");
  return `<section class="payment glass" id="payment"><div class="lbl">${esc(t("pay_title"))}</div>
    <div class="two"><div id="p-own"><span>${esc(t("pay_own"))}</span><b>${esc(money(p.own_out))}</b></div>
      ${mode() === "old_car" ? `<div id="p-saved"><span>${esc(t("saved"))}</span><b class="${s.total_savings < 0 ? "neg" : "pos"}">${s.account_check?.length ? "≈ " : ""}${esc(signedEur(s.total_savings))}</b></div>` : ""}</div>
    <div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(p.progress_pct)}"><i data-w="${p.progress_pct}" style="background:linear-gradient(90deg,var(--pos),var(--acc))"></i></div>
    <p class="muted">${esc(t("pay_progress", { x: money(p.paid_total), y: money(p.total), p: num(p.progress_pct, 0) }))}</p>
    ${p.count > 0 ? line("p-rates", `${t("pay_rates", { n: p.paid_count, m: p.count })} · ${money(p.amount)}${p.next ? ` · ${t("pay_next", { date: dateLabel(p.next) })}` : ""}`) : ""}
    ${line("p-left", left ? t("pay_left", { list: left }) : t("pay_done"))}
    ${p.down > 0 && mode() === "old_car" ? line("p-down", t("pay_down", { all: money(p.down), old: money(p.down_old), own: money(p.down_own) })) : ""}
    ${p.balloon > 0 && p.balloon_old > 0 ? line("p-balloon", t("pay_balloon", { all: money(p.balloon), old: money(p.balloon_old), own: money(p.balloon_own) })) : ""}
    ${p.old_car > 0 ? line("p-old", t("pay_old_car", { ref: ov.ref_name, amount: money(p.old_car) })) : ""}
    ${wrong}</section>`;
}

/** What the car is compared with (beta 10): none | old_car | reference. */
const mode = () => state.ov.compare || "old_car";

/** Waiting entries, doubles, "where was it": on top of the overview. */
function noticesHtml() {
  const waiting = movements().filter((m) => m.entry?.confirm).slice(0, 3);
  const banner = waiting.map((m) => `<button class="note warn banner" data-open="${esc(m.id)}"><b>🔌 ${esc(t("confirm_banner", { kwh: num(m.kwh, 1) }))}</b>${esc(relativeDay(m.date))} · ${m.unpriced ? esc(t("no_cost")) : eur(m.cost, 2)}</button>`).join("");
  return `${doublesHtml()}${banner}${whereBanner()}`;
}

function topHtml(sub) {
  const { ov } = state;
  return `<header class="top"><div><h1>${esc(ov.title)}${state.offline ? `<span class="offline-badge">${esc(t("offline"))}</span>` : ""}</h1>
      <div class="sub">${esc(sub)}</div></div></header>`;
}

/** The next road tax, insurance or service: from the days set in the options. */
function nextFixedTile(ov) {
  const n = ov.next_fixed;
  const body = n ? `<div class="v">${eur(n.amount)}</div><div class="s">${esc(t(`fixed_${n.kind}`))} · ${esc(dateLabel(n.date))}</div>`
    : `<div class="v">–</div><div class="s">${esc(t("next_fixed_none"))}</div>`;
  return `<div class="tile glass" id="next-fixed"><div class="ic">📅</div>${body}<div class="s">${esc(t("next_fixed"))}</div></div>`;
}

/** The total cost of owning the car, if asked for in the options. */
function tcoHtml(ov) {
  const c = ov.tco;
  if (!c) return "";
  const how = c.purchase_how === "plan" ? t("tco_purchase_plan") : c.purchase_how === "depreciation" ? t("tco_purchase_depr") : t("tco_purchase_spread", { n: num(c.years, 0) });
  const row = (label, value) => `<div><span>${esc(label)}</span><span>${esc(value)}</span></div>`;
  const per = [c.per_month != null ? t("tco_month", { x: eur(c.per_month, 0) }) : "", c.per_km != null ? t("tco_km", { x: eur(c.per_km, 2) }) : ""].filter(Boolean).join(" · ");
  return `<section class="real glass" id="tco"><div class="lbl">${esc(t("tco_title"))}</div><div class="kv">
      ${row(t("tco_energy"), eur(c.energy, 0))}${row(t("tco_fixed"), eur(c.fixed, 0))}${row(how, eur(c.purchase, 0))}
      <div class="tot"><span>${esc(t("total"))}</span><b>${esc(eur(c.total, 0))}</b></div></div>
    ${per ? `<p class="muted" id="tco-per">${esc(per)}</p>` : ""}</section>`;
}

/** The km MEASURED from the car's readings (051b2): big, only what was measured since the
 * first reading; the estimate of the km before apart and small; the total of all the km on one
 * line; then this week, this month or all, and the last trips. */
function kmSplitHtml(s) {
  if (!s.ev_share_measured || !s.km_measured_since || state.ov.vehicle_type !== "phev") return "";
  const periods = s.km_periods || {};
  const all = { ev_km: s.ev_km_measured ?? 0, petrol_km: s.petrol_km_measured ?? 0 };
  const ev = all.ev_km ?? 0, petrol = all.petrol_km ?? 0, measured = ev + petrol;
  const est = (s.before_ev_km ?? 0) + (s.before_petrol_km ?? 0);
  if (measured < 1 && est < 1) return "";
  const pe = measured >= 1 ? Math.round((ev / measured) * 100) : null;
  const line = (id, text, cls = "muted") => `<p class="${cls}" id="${id}">${esc(text)}</p>`;
  const since = `${s.km_measured_since.slice(8, 10)}/${s.km_measured_since.slice(5, 7)}`;
  const kmPair = (e, p) => `⚡ ${num(e, 0)} km · ⛽ ${num(p, 0)} km`;
  const head = `${kmPair(ev, petrol)}${pe != null ? ` → ${t("km_pct_ev", { pct: pe })}` : ""}`;
  const before = s.before_km >= 1 && s.before_ev_km != null
    ? line("km-before", t("km_before_est", { km: [s.before_ev_km >= 0.5 ? `⚡ ${num(s.before_ev_km, 0)} km` : "", s.before_petrol_km >= 0.5 ? `⛽ ${num(s.before_petrol_km, 0)} km` : ""].filter(Boolean).join(" · ") || "0 km" }), "est") : "";
  const total = s.km_driven >= 1 && s.before_km >= 1
    ? line("km-total", t("km_total_line", { km: num(s.km_driven, 0), pct: num(s.ev_share_pct ?? 0, 0) })) : "";
  const per100 = [
    // one electric consumption (0.5 rc 7): the driving kWh over the electric km, or "not enough data"
    s.ev_kwh_100_measured != null ? t("electric_real", { c: num(s.ev_kwh_100_measured, 1) }) : t("electric_few"),
    s.petrol_l_100_measured != null ? t("petrol_real", { c: num(s.petrol_l_100_measured, 1) }) : "",
  ].filter(Boolean).join(" · ");
  // standing: the climate and the standby (losses) apart, each only from 0.5 kWh
  const climate = s.climate_week_kwh ?? 0, standby = Math.max(0, (s.idle_week_kwh ?? 0) - climate);
  const stand = [
    climate >= 0.5 ? t("km_climate_week", { kwh: num(climate, 1) }) : "",
    standby >= 0.5 ? t("km_standby_week", { kwh: num(standby, 1) }) : "",
  ].filter(Boolean).join(" · ");
  const bar = pe != null ? `<div class="splitbar" role="img" aria-label="${esc(`⚡ ${pe} % · ⛽ ${100 - pe} %`)}"><i class="ev" style="width:${pe}%"></i><i class="pe" style="width:${100 - pe}%"></i></div>` : "";
  return `<section class="kmsplit glass" id="km-split"><div class="lbl">${esc(t("km_since_measured", { date: since }))}</div>
      <b class="kmhead" id="km-head">${esc(head)}</b>${bar}
      ${before}${total}
      ${per100 ? line("km-per100", per100) : ""}${stand ? line("km-idle", stand) : ""}
      ${kmPeriodsHtml(periods)}</section>${tripsHtml(s.trips || [])}`;
}

/** This week · This month · Since always: measured km, kWh, litres and what they cost. */
function kmPeriodsHtml(periods) {
  const keys = ["week", "month", "all"].filter((k) => periods[k]);
  if (!keys.length) return "";
  const on = keys.includes(state.kmPeriod) ? state.kmPeriod : keys[0];
  const p = periods[on];
  const tab = (k) => `<button type="button" role="tab" aria-selected="${k === on}" class="${k === on ? "on" : ""}" data-kmper="${k}">${esc(t(`km_per_${k}`))}</button>`;
  const cell = (id, label, value) => `<div id="${id}"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;
  const estKm = (p.est_ev_km ?? 0) + (p.est_petrol_km ?? 0);
  const est = estKm >= 0.5 ? `<p class="est" id="km-per-est">${esc(t(p.est_included ? "km_per_est_in" : "km_per_est", { km: [p.est_ev_km >= 0.5 ? `⚡ ${num(p.est_ev_km, 0)} km` : "", p.est_petrol_km >= 0.5 ? `⛽ ${num(p.est_petrol_km, 0)} km` : ""].filter(Boolean).join(" · ") }))}</p>` : "";
  return `<div class="kmtabs" role="tablist" id="km-tabs">${keys.map(tab).join("")}</div>
    <div class="kmper" id="km-per" data-per="${on}">
      ${cell("km-per-ev", t("km_ev"), `${num(p.ev_km, 0)} km`)}${cell("km-per-petrol", t("km_petrol"), `${num(p.petrol_km, 0)} km`)}
      ${p.other_km >= 0.5 ? cell("km-per-other", t("km_unassigned"), `${num(p.other_km, 0)} km`) : ""}
      ${cell("km-per-pct", t("km_per_pct"), p.ev_pct != null ? `${num(p.ev_pct, 0)} %` : "–")}
      ${cell("km-per-kwh", t("km_per_kwh"), `${num(p.kwh, 1)} kWh`)}${cell("km-per-l", t("km_per_l"), `${num(p.l, 1)} L`)}
      ${cell("km-per-cost", t("km_per_cost"), p.cost != null ? eur(p.cost, 2) : "–")}
    </div>${est}`;
}

/** The last trips, from the km and the car moving: when, how far, on what, what it took. */
function tripsHtml(trips) {
  const shown = trips.filter((x) => x.km >= 0.5).slice(0, 10);
  if (!shown.length) return "";
  const kinds = { ev: ["⚡", "trip_ev"], petrol: ["⛽", "trip_petrol"], mixed: ["⚡⛽", "trip_mixed"], unknown: ["…", "trip_unknown"] };
  const row = (x) => {
    const [mark, key] = kinds[x.kind] || kinds.unknown;
    const start = new Date(x.start);
    const about = x.approx ? "≈ " : "";
    const used = [x.kwh >= 0.05 ? `${num(x.kwh, 1)} kWh` : "", x.l >= 0.05 ? `${num(x.l, 1)} L` : ""].filter(Boolean).join(" · ");
    const route = tripRoute(x);
    const open = state.openTrip === x.start;
    return `<div class="trip" data-kind="${esc(x.kind)}"><button type="button" class="head" data-trip="${esc(x.start)}" aria-expanded="${open}"><div class="badge">${mark}</div>
      <div class="m"><div class="t">${esc(`${relativeDay(isoDay(start))} · ${about}${clock(start)}${x.end ? ` → ${arrival(start, new Date(x.end))}` : ""}`)} · <b>${esc(num(x.km, 1))} km</b></div>
      ${route ? `<div class="route">${esc(route)}</div>` : ""}
      <div class="d">${esc([t(key), used, x.clim_kwh >= 0.05 ? t("trip_clim", { kwh: num(x.clim_kwh, 1) }) : ""].filter(Boolean).join(" · "))}${x.check ? " · ⚠️" : ""}</div></div>
      <div class="v">${x.cost != null ? eur(x.cost, 2) : "–"}</div></button>${open ? tripDetail(x) : ""}</div>`;
  };
  return `<div class="sec"><h2>${esc(t("trips_title"))}</h2></div><section class="list glass trips" id="km-trips">${shown.map(row).join("")}</section>`;
}
/** "Town A (IT) → Town B (DE)": the country only when it changes. */
function tripRoute(x) {
  if (!x.from && !x.to) return "";
  // one end unknown: only the other, with its country
  if (!x.from || !x.to) {
    const p = x.from || x.to;
    const one = `${p.home ? t("trip_home") : p.name}${p.country ? ` (${p.country})` : ""}`;
    return x.from ? `${one} →` : `→ ${one}`;
  }
  const abroad = x.from?.country && x.to?.country && x.from.country !== x.to.country;
  const name = (p) => (`${p.home ? t("trip_home") : p.name}${abroad && p.country ? ` (${p.country})` : ""}`);
  return `${name(x.from)} → ${name(x.to)}`;
}
/** The time of arrival, with its day when it is not the day of departure. */
const arrival = (start, end) => (isoDay(start) === isoDay(end) ? clock(end) : `${relativeDay(isoDay(end))} ${clock(end)}`);
/** An end of the trip has no town: where the option for the towns is. */
const townsLink = (x) => (auth.EMBEDDED && (!x.from || !x.to) ? `<p><a href="${auth.BASE}/config/integrations/integration/car_costs" target="_blank" rel="noopener">${esc(t("trip_towns"))} ↗</a></p>` : "");
const duration = (min) => (min >= 60 ? `${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")} min` : `${min} min`);

/** What a tapped trip shows: driving, stops, the km of each kind and its legs. */
function tripDetail(x) {
  const line = (text, cls = "") => `<p class="${cls}">${esc(text)}</p>`;
  const km = (y) => `⚡ ${num(y.ev_km, 0)} km · ⛽ ${num(y.petrol_km, 0)} km`;
  const times = [x.drive_min ? t("trip_drive", { time: duration(x.drive_min) }) : "", x.stops != null ? t("trip_stops", { n: x.stops }) : ""].filter(Boolean).join(" · ");
  const legs = (x.legs || []).length > 1 ? `<div class="legs">${x.legs.map((l) => `<div class="leg"><span>${esc(`${clock(new Date(l.start))} → ${clock(new Date(l.end))}`)} · ${esc(num(l.km, 0))} km</span><span>${esc([l.kwh >= 0.05 ? `${num(l.kwh, 1)} kWh` : "", l.l >= 0.05 ? `${num(l.l, 1)} L` : ""].filter(Boolean).join(" · "))}</span></div>`).join("")}</div>` : "";
  return `<div class="more">${times ? line(times) : ""}${x.ev_km != null ? line(km(x)) : ""}
    ${x.approx ? line(t("trip_approx"), "muted") : ""}${x.check ? line(t("trip_check", { car: num(x.car_l, 1), ours: num(x.l, 1) }), "warn") : ""}${legs}${townsLink(x)}</div>`;
}
const clock = (d) => `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;

/** "since 02/12: 100 % electric" once there are measured km and an estimate before them. */
function measuredShare(s) {
  const all = s.km_periods?.all;
  if (!s.km_measured_since || !all || all.ev_pct == null || !(s.before_km >= 1)) return null;
  return t("km_pill_since", { date: `${s.km_measured_since.slice(8, 10)}/${s.km_measured_since.slice(5, 7)}`, pct: num(all.ev_pct, 0) });
}

/** Same km (051b2): how many of them were measured, how many estimated before the readings. */
function vsKmHtml(s) {
  if (!s.km_measured_since || !(s.before_km >= 1) || !(s.km_driven >= 1)) return "";
  const measured = Math.max(0, s.km_driven - s.before_km);
  return `<div class="muted est" id="vs-km">${esc(t("vs_km_split", { m: num(measured, 0), e: num(s.before_km, 0) }))}</div>`;
}

/** Only what the car costs, no other car (beta 10): spent, real cost of the km, €/100 km, km. */
function spendHtml() {
  const { ov, hist } = state, s = ov.summary;
  const now = new Date();
  const month = hist.months.find((m) => m.month === `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`);
  const share = measuredShare(s) ?? (s.ev_share_pct != null ? t(s.ev_share_measured ? "ev_share_real" : "ev_share", { pct: num(s.ev_share_pct, 0) }) : "");
  const per100 = [[s.fuel_cost_per_100km, "per100_fuel"], [s.electricity_cost_per_100km, "per100_el"]]
    .filter(([v]) => v != null).map(([v, k]) => `${t(k)} ${eur(v, 2)}`).join(" · ");
  const months = hist.months.slice(-3);
  const moves = movements().slice(0, 3);
  return `${topHtml(`${t("since", { date: dateLabel(ov.start_date) })} · ${days(s.days)}`)}
    ${noticesHtml()}
    <section class="hero glass spend" id="spend-hero"><div>
      <div class="lbl">${esc(t("spent"))}</div><div class="big">${eur(s.energy_cost)}</div>
      <div class="muted" id="spent-month">${esc(t("spent_month", { x: eur(month ? month.energy_cost : 0, 2) }))}</div>
      <div class="pill" id="km-line">🛣️ ${esc([t("km_done", { km: num(s.km_driven, 0) }), share].filter(Boolean).join(" · "))}</div></div></section>
    ${kmSplitHtml(s)}
    ${realHtml(s)}
    <div class="grid">
      <div class="tile glass"><div class="ic">⛽</div><div class="v">${eur(s.fuel_cost)}</div><div class="s">${esc(t("tile_fuel"))} · ${esc(t("tile_fuel_sub", { l: num(s.fuel_liters, 0), c: num(s.petrol_consumption ?? s.avg_fuel_consumption, 1) }))}</div></div>
      <div class="tile glass"><div class="ic">⚡</div><div class="v">${eur(s.electricity_cost)}</div><div class="s">${esc(t("tile_power"))} · ${esc(t("tile_power_sub", { kwh: num(s.electricity_kwh, 0) }))}<br>${esc(t("of_home", { kwh: num(s.home_total_kwh ?? s.home_kwh, 0) }))}</div></div>
      <div class="tile glass" id="per100"><div class="ic">📏</div><div class="v">${s.cost_per_100km != null ? eur(s.cost_per_100km, 2) : "–"}</div><div class="s">${esc(t("per100_mix"))}${per100 ? `<br>${esc(per100)}` : ""}</div></div>
      ${nextFixedTile(ov)}
    </div>
    ${paymentHtml(ov)}
    ${tcoHtml(ov)}
    ${months.length ? `<section class="chart glass"><div class="lbl">${esc(t("ch_cat"))}</div>${stackChart(months, categories(), { height: 100 })}<div class="readout" data-readout></div></section>` : ""}
    <div class="sec"><h2>${esc(t("last_moves"))}</h2><button data-goto="log">${esc(t("all"))}</button></div>
    <section class="list glass">${moves.length ? moves.map((m) => rowHtml(m)).join("") : `<div class="empty">${esc(t("no_moves"))}</div>`}</section>
    ${includedHtml(ov)}`;
}

/** The kinds of spending, for the bars of each month. */
const categories = () => [
  { key: "fuel_cost", label: t("legend_fuel"), fill: "#ffb36b" },
  { key: "public_cost", label: t("legend_public"), fill: "#7ee8fa" },
  { key: "home_cost", label: t("legend_home"), fill: "#5ef0a0" },
];

/** Compared with a reference car: what it would have cost for the same km, and the difference. */
function refHeroHtml(s) {
  const diff = s.reference_cost - s.real_cost;
  return `<section class="hero glass spend" id="ref-hero"><div>
      <div class="lbl">${esc(t("ref_would", { ref: state.ov.ref_name }))}</div><div class="big">${eur(s.reference_cost)}</div>
      <div class="muted" id="ref-diff">${esc(t(diff >= 0 ? "ref_more" : "ref_less", { x: eur(Math.abs(diff)) }))}</div>
      <div class="muted">${esc(t("ref_you", { x: eur(s.real_cost) }))}</div>${refNotesHtml(s)}</div></section>`;
}

function overviewHtml() {
  if (mode() === "none") return spendHtml();
  const { ov, hist } = state, s = ov.summary;
  const ringPct = Math.max(0, Math.min(100, s.amortization ?? 0));
  const max = Math.max(1, s.real_cost, s.reference_cost);
  const w = (v) => (v <= 0 ? 0 : Math.max(3, (v / max) * 100));
  const measuredPct = measuredShare(s);
  const ev = measuredPct ? ` · ${measuredPct}` : s.ev_share_pct != null ? ` · ${t(s.ev_share_measured ? "ev_share_real" : "ev_share", { pct: num(s.ev_share_pct, 0) })}`
    : ov.vehicle_type === "phev" && s.km_driven >= 1 ? ` · ${t("ev_share_unknown")}` : "";
  // Consumption on each kind of km, once the km sensors tell them apart.
  const real = s.ev_share_measured ? [
    s.petrol_consumption != null ? t("petrol_real", { c: num(s.petrol_consumption, 1) }) : "",
    s.electric_consumption != null ? t("electric_real", { c: num(s.electric_consumption, 1) }) : "",
  ].filter(Boolean).join(" · ") : "";
  const per100 = s.cost_per_100km != null && s.reference_cost_per_100km != null
    ? t("per100", { a: eur(s.cost_per_100km, 2), b: eur(s.reference_cost_per_100km, 2) }) : "";
  const months = hist.months.slice(-3);
  const moves = movements().slice(0, 3);
  const cls = (n) => (n == null ? "" : n < 0 ? "neg" : "pos");
  const waiting = movements().filter((m) => m.entry?.confirm).slice(0, 3);
  const banner = waiting.map((m) => `<button class="note warn banner" data-open="${esc(m.id)}"><b>🔌 ${esc(t("confirm_banner", { kwh: num(m.kwh, 1) }))}</b>${esc(relativeDay(m.date))} · ${m.unpriced ? esc(t("no_cost")) : eur(m.cost, 2)}</button>`).join("");
  return `<header class="top"><div><h1>${esc(ov.title)}${state.offline ? `<span class="offline-badge">${esc(t("offline"))}</span>` : ""}</h1>
      <div class="sub">vs ${esc(ov.ref_name)} · ${esc(t("since", { date: dateLabel(ov.start_date) }))} · ${esc(days(s.days))}</div></div></header>
    ${doublesHtml()}${banner}${whereBanner()}
    ${mode() === "reference" && !(s.investment > 0) ? refHeroHtml(s) : `<section class="hero glass">
      <div class="ring"><svg width="132" height="132" viewBox="0 0 132 132"><defs><linearGradient id="rg" x1="0" x2="1"><stop offset="0" stop-color="#5ef0a0"/><stop offset="1" stop-color="#7ee8fa"/></linearGradient></defs>
        <circle cx="66" cy="66" r="56" fill="none" class="ring-track" stroke-width="14"/>
        <circle class="fg" cx="66" cy="66" r="56" fill="none" stroke="url(#rg)" stroke-width="14" stroke-linecap="round" stroke-dasharray="${RING.toFixed(1)}" stroke-dashoffset="${RING.toFixed(1)}" data-off="${(RING * (1 - ringPct / 100)).toFixed(1)}"/></svg>
        <div class="c"><b>${s.amortization == null ? "–" : pct(s.amortization)}</b><span>${esc(t("repaid"))}</span></div></div>
      <div><div class="lbl">${esc(t("saved"))}</div><div class="big ${cls(s.total_savings)}">${s.account_check?.length ? "≈ " : ""}${signedEur(s.total_savings)}</div>
        <div class="muted">${esc(t("on_invested", { amount: eur(s.investment) }))}</div>
        ${ov.payment ? `<div class="muted" id="hero-own">${esc(t("pay_own_hero", { amount: eur(ov.payment.own_out) }))}</div>` : ""}
        <div class="pill">🏁 ${esc(breakEvenText(s))}</div>${refNotesHtml(s)}</div>
    </section>`}
    <section class="vs glass"><div class="lbl">${esc(t("same_km", { km: num(s.km_driven, 0) }))}</div>
      <div class="vsrow"><div>🚙 ${esc(shortName(ov.title))}</div><div class="bar"><i data-w="${w(s.real_cost)}" style="background:linear-gradient(90deg,var(--pos),var(--acc))"></i></div><div class="n">${eur(s.real_cost)}</div></div>
      <div class="vsrow"><div>🚗 ${esc(shortName(ov.ref_name))}</div><div class="bar"><i data-w="${w(s.reference_cost)}" style="background:linear-gradient(90deg,#ffb36b,var(--neg))"></i></div><div class="n">${eur(s.reference_cost)}</div></div>
      <div class="muted">${esc(per100)}${esc(ev)}</div>${real ? `<div class="muted">${esc(real)}</div>` : ""}${vsKmHtml(s)}</section>
    ${kmSplitHtml(s)}
    ${realHtml(s)}
    ${paymentHtml(ov)}
    <div class="grid">
      <div class="tile glass"><div class="ic">⛽</div><div class="v">${eur(s.fuel_cost)}</div><div class="s">${esc(t("tile_fuel"))} · ${esc(t("tile_fuel_sub", { l: num(s.fuel_liters, 0), c: num(s.petrol_consumption ?? s.avg_fuel_consumption, 1) }))}</div></div>
      <div class="tile glass"><div class="ic">⚡</div><div class="v">${eur(s.electricity_cost)}</div><div class="s">${esc(t("tile_power"))} · ${esc(t("tile_power_sub", { kwh: num(s.electricity_kwh, 0) }))}<br>${esc(t("of_home", { kwh: num(s.home_total_kwh ?? s.home_kwh, 0) }))}</div></div>
      <div class="tile glass"><div class="ic">📄</div><div class="v ${cls(s.fixed_cost_savings)}">${signedEur(s.fixed_cost_savings)}</div><div class="s">${esc(t("tile_fixed"))}</div></div>
      <div class="tile glass"><div class="ic">📈</div><div class="v ${cls(s.savings_per_month)}">${signedEur(s.savings_per_month)}</div><div class="s">${esc(t("tile_month"))}</div></div>
    </div>
    ${months.length ? `<section class="chart glass"><div class="lbl">${esc(t("spend_month"))}</div>
      ${barsChart(months, { height: 100, a: { key: "reference_cost", label: ov.ref_name, fill: "rgba(255,138,128,.55)" }, b: { key: "real_cost", label: ov.title, fill: "url(#new)" } })}
      <div class="readout" data-readout></div></section>` : ""}
    <div class="sec"><h2>${esc(t("last_moves"))}</h2><button data-goto="log">${esc(t("all"))}</button></div>
    <section class="list glass">${moves.length ? moves.map((m) => rowHtml(m)).join("") : `<div class="empty">${esc(t("no_moves"))}</div>`}</section>
    ${includedHtml(ov)}`;
}

/** Two entries that look like one charge: asked, nothing is removed by itself. */
function doublesHtml() {
  if (state.perm !== "edit") return "";
  const day = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
  return (state.ov.doubles || []).slice(0, 3).map((d) => {
    const unit = d.kind === "refuel" ? "L" : "kWh";
    const line = (label, date, amount, cost, name = "") => `<span class="dline">${esc(t(label))}: ${esc([day(date), `${num(amount, 2)} ${unit}`, name].filter(Boolean).join(" · "))} · ${cost == null ? esc(t("no_cost")) : eur(cost, 2)}</span>`;
    const button = (merge, label, cls) => `<button class="btn ${cls}" data-settle="${merge}" data-auto="${esc(d.auto)}" data-other="${esc(d.other)}">${esc(t(label))}</button>`;
    return `<div class="note warn double"><b>⚠️ ${esc(t(d.kind === "refuel" ? "double_fuel" : "double_charge", { date: day(d.date) }))}</b>
      ${line("double_auto", d.date, d.amount, d.cost)}${line("double_other", d.other_date, d.other_amount, d.other_cost, d.other_station)}
      <div class="btns two">${button(1, "double_merge", "")}${button(0, "double_keep", "ghost")}</div></div>`;
  }).join("");
}

/** Charges where no source has a station: their name is asked, once each. */
function whereBanner() {
  if (state.perm !== "edit") return "";
  return movements().filter((m) => m.entry?.ask_station && !m.entry.station).slice(0, 1)
    .map((m) => `<button class="note banner" data-askwhere="${esc(m.id)}"><b>📍 ${esc(t("where_title"))}</b>${esc(`${num(m.kwh, 1)} kWh · ${relativeDay(m.date)}`)}</button>`).join("");
}

let includedOpen = false;   // stays as the person left it, also across refreshes
function includedHtml(ov) {
  const extra = [ov.has_repairs && t("incl_repairs"), ov.has_depreciation && t("incl_depreciation")].filter(Boolean);
  const m = ov.compare || "old_car";
  const compared = m === "none" ? [t("incl_none")]
    : [t("incl_ref", { ref: ov.ref_name }), t("incl_fixed"), m === "old_car" ? t("incl_invest") : ov.summary.investment > 0 ? t("incl_ref_invest") : t("incl_no_invest")];
  const lines = [t("incl_energy"), ...compared, ov.tco ? t("incl_tco") : "", t("incl_not"),
    extra.length ? t("incl_with", { list: extra.join(", ") }) : "",
    ov.summary.card_fees > 0 ? t("card_fees_line", { x: eur(ov.summary.card_fees, 2) }) : ""].filter(Boolean);
  return `<details class="included glass" id="included" ${includedOpen ? "open" : ""}><summary>${esc(t("incl_title"))}</summary>
    <ul>${lines.map((l) => `<li>${esc(l)}</li>`).join("")}</ul></details>`;
}

// ------------------------------------------------------------------ log tab
function logHtml() {
  const f = state.filter, needle = state.q.trim().toLowerCase();
  let items = movements().filter((m) => (f === "fuel" ? m.kind === "refuel" : f === "charges" ? m.kind === "charge" : f === "home" ? m.kind === "charge" && m.home : true));
  if (needle) items = items.filter((m) => (m.station || "").toLowerCase().includes(needle));
  const groups = new Map();
  for (const m of items) { const k = m.date.slice(0, 7); (groups.get(k) || groups.set(k, []).get(k)).push(m); }
  const chip = (id, label) => `<button class="chip ${f === id ? "on" : ""}" data-filter="${id}">${esc(label)}</button>`;
  const body = [...groups].map(([ym, list]) => `<div class="monthhead"><h3>${esc(monthLabel(ym))}</h3><span>${esc(t("month_total"))} ${eur(list.reduce((a, m) => a + m.cost, 0), 2)}</span></div>
      <section class="list glass">${list.map((m) => rowHtml(m, { actions: true })).join("")}</section>`).join("");
  return `<header class="top"><div><h1>${esc(t("nav_log"))}${state.offline ? `<span class="offline-badge">${esc(t("offline"))}</span>` : ""}</h1></div></header>
    <div class="chips">${chip("all", t("f_all"))}${chip("fuel", t("f_fuel"))}${chip("charges", t("f_charges"))}${chip("home", t("f_home"))}</div>
    ${doublesHtml()}
    <input class="search" id="search" type="search" placeholder="${esc(t("search"))}" value="${esc(state.q)}" enterkeyhint="search" autocomplete="off">
    ${body || `<div class="empty">${esc(needle ? t("nothing_found") : t("no_moves"))}</div>`}`;
}

// --------------------------------------------------------------- charts tab
function rangeData() {
  const all = state.hist.months;
  const months = state.range ? all.slice(-state.range) : all;
  const from = months.length ? `${months[0].month}-01` : "0000";
  return { months, daily: state.hist.daily.filter((p) => p.date >= from) };
}

/** The measured km (0.5 rc 3) by day, week or month: the groups of km_days. */
function kmGroups() {
  const rows = state.hist.km_days || [];
  const by = state.kmBy || "day";
  const keyOf = (d) => {
    if (by === "month") return d.slice(0, 7);
    if (by === "week") { const x = parseDay(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return isoDay(x); }
    return d;
  };
  const groups = new Map();
  for (const r of rows) {
    const k = keyOf(r.date);
    const g = groups.get(k) || { key: k, ev_km: 0, petrol_km: 0, kwh: 0, l: 0, idle_kwh: 0, climate_kwh: 0 };
    for (const f of ["ev_km", "petrol_km", "kwh", "l", "idle_kwh", "climate_kwh"]) g[f] += r[f] || 0;
    groups.set(k, g);
  }
  const out = [...groups.values()].sort((a, b) => a.key.localeCompare(b.key)).map((g) => ({ ...g, stops_kwh: Math.max(0, g.idle_kwh - g.climate_kwh) }));
  return out.slice(by === "month" ? -12 : by === "week" ? -12 : -14);
}

function kmChartsHtml(card, none, dot) {
  if (state.ov.vehicle_type !== "phev" || !(state.hist.km_days || []).length) return "";
  const by = state.kmBy || "day";
  const groups = kmGroups();
  const name = (g) => (by === "month" ? monthLabel(g.key) : by === "week" ? t("km_week_of", { date: dateLabel(g.key) }) : dateLabel(g.key));
  const tick = (g) => (by === "month" ? monthLabel(g.key, false) : g.key.slice(8, 10) + "/" + g.key.slice(5, 7));
  const opts = (unit, digits) => ({ name, tick, fmt: (v) => `${num(v, digits)} ${unit}` });
  const chip = (id, label) => `<button class="chip ${by === id ? "on" : ""}" data-kmby="${id}">${esc(label)}</button>`;
  const kmParts = [{ key: "ev_km", label: t("km_ev"), fill: "#5ef0a0" }, { key: "petrol_km", label: t("km_petrol"), fill: "#ffb36b" }];
  const idleParts = [{ key: "climate_kwh", label: t("km_climate"), fill: "#7ee8fa" }, { key: "stops_kwh", label: t("km_stops"), fill: "#b39dff" }];
  const at = (g) => parseDay(by === "month" ? `${g.key}-15` : g.key);
  const rate = (value, km) => groups.filter((g) => g[km] >= 10).map((g) => ({ t: at(g), y: (g[value] / g[km]) * 100 }));
  const ev100 = rate("kwh", "ev_km"), pe100 = rate("l", "petrol_km");
  const twice = (p) => (p.length === 1 ? [p[0], { ...p[0], t: new Date(+p[0].t + 86400000) }] : p);
  const lines = [ev100.length && { points: twice(ev100), color: "#5ef0a0" }, pe100.length && { points: twice(pe100), color: "#ffb36b" }].filter(Boolean);
  const legend = (parts) => `<div class="legend">${parts.map((p) => `<span>${dot(p.fill)}${esc(p.label)}</span>`).join("")}</div>`;
  const idle = groups.some((g) => g.idle_kwh > 0);
  return `<div class="chips" id="km-by">${chip("day", t("km_by_day"))}${chip("week", t("km_by_week"))}${chip("month", t("km_by_month"))}</div>
    ${card(t("ch_km"), groups.length ? stackChart(groups, kmParts, opts("km", 0)) : none, legend(kmParts))}
    ${lines.length ? card(t("ch_km_per100"), lineChart(lines, { yFmt: (v) => num(v, 1) }),
      `<div class="legend">${ev100.length ? `<span>${dot("#5ef0a0")}kWh/100 km</span>` : ""}${pe100.length ? `<span>${dot("#ffb36b")}L/100 km</span>` : ""}</div>`) : ""}
    ${idle ? card(t("ch_idle"), stackChart(groups, idleParts, opts("kWh", 1)), legend(idleParts)) : ""}`;
}

/** €/100 km in time: each day's true cost, averaged over 7 days; days under 10 km are left out.
 *  Without the drives (no day costs) the totals so far. */
function per100Days(hist, per) {
  const rows = (hist.day_costs || []).filter((d) => d.km >= 10);
  if (!rows.length) return per.map((p) => ({ t: parseDay(p.date), y: (p.real_cost / p.km) * 100 }));
  return rows.map((d) => {
    const at = parseDay(d.date);
    const week = rows.filter((x) => { const back = (at - parseDay(x.date)) / 86400000; return back >= 0 && back < 6.5; });
    const sum = (k) => week.reduce((a, x) => a + x[k], 0);
    return { t: at, y: (sum("cost") / sum("km")) * 100 };
  });
}

/** Next to the comparison: the price of the other car's fuel used, and since when; and what the
 *  comparison leaves out, with where to add it. */
function refNotesHtml(s) {
  const link = auth.EMBEDDED ? ` <a href="${auth.BASE}/config/integrations/integration/car_costs" target="_blank" rel="noopener">${esc(t("add_them"))} ↗</a>` : "";
  const price = !s.ref_price_auto && s.ref_fuel_price != null && s.ref_fuel_price_since
    ? `<div class="muted" id="ref-price">${esc(t("ref_price_used", { price: eur(s.ref_fuel_price, 3), date: dateLabel(s.ref_fuel_price_since) }))}</div>` : "";
  const missing = s.fixed_not_included ? `<div class="muted" id="ref-nofixed">${esc(t("fixed_not_included"))}.${link}</div>` : "";
  return (s.ref_price_auto ? avgPriceHtml(s) : price) + missing;
}

/** 057b1: the average price of the other car's fuel over the km, and where the prices are from. */
function avgPriceHtml(s) {
  const avg = s.ref_price_avg == null ? "" : `${t(`fuel_${s.ref_fuel}`)} ${t("price_avg", { price: eur(s.ref_price_avg, 2) })} · `;
  const approx = s.ref_price_approx ? " ≈" : "";
  const key = s.ref_key_missing ? `<div class="note warn" id="ref-nokey">${esc(t("price_no_key"))} <button class="btn ghost" data-goto="settings" data-fold="keys">${esc(t("set_keys"))}</button></div>` : "";
  return `<div class="muted" id="ref-avg">${esc(avg + t("price_counts", { a: s.ref_auto_count, m: s.ref_hand_count }) + approx)}</div>${key}`;
}

function chartsHtml() {
  const { ov, hist } = state;
  const { months, daily } = rangeData();
  const chip = (n, label) => `<button class="chip ${state.range === n ? "on" : ""}" data-range="${n}">${esc(label)}</button>`;
  const dot = (c) => `<i style="background:${c}"></i>`;
  const pts = (key) => daily.map((p) => ({ t: parseDay(p.date), y: p[key] }));
  const saved = ov.summary.total_savings, inv = hist.investment;
  const bestSaved = Math.max(saved, ...daily.map((p) => p.total_savings));
  // The break-even line only appears once the savings are a visible part of the investment.
  const showGoal = inv > 0 && bestSaved >= inv * 0.25;
  const cum = lineChart([{ points: pts("total_savings"), color: "var(--pos)", area: true }], {
    goal: showGoal ? { y: inv, label: t("ch_goal", { amount: eur(inv) }) } : null,
    yFmt: (v) => (Math.abs(v) >= 1000 ? `${num(v / 1000, 1)}k` : num(v, 0)),
  });
  const per = daily.filter((p) => p.km >= 50);
  const real100 = per100Days(hist, per);
  const per100 = lineChart([
    { points: per.map((p) => ({ t: parseDay(p.date), y: (p.reference_cost / p.km) * 100 })), color: "var(--neg)", dash: true },
    { points: real100, color: "var(--pos)" },
  ], { yFmt: (v) => num(v, 1) });
  const sum = (k) => months.reduce((a, m) => a + m[k], 0);
  const split = [
    { value: sum("fuel_cost"), color: "#ffb36b", label: t("legend_fuel") },
    { value: sum("public_cost"), color: "#7ee8fa", label: t("legend_public") },
    { value: sum("home_cost"), color: "#5ef0a0", label: t("legend_home") },
  ];
  const total = split.reduce((a, p) => a + p.value, 0);
  const none = `<div class="empty">${esc(t("ch_no_data"))}</div>`;
  const card = (title, inner, extra = "") => `<section class="chart glass"><div class="lbl">${esc(title)}</div>${inner}${extra}<div class="readout" data-readout></div></section>`;
  const splitCard = card(t("ch_split"), total > 0 ? `<div class="donut-wrap">${donut(split, eur(total), t("total"))}
      <div>${split.map((p) => `<div class="legend" style="margin:6px 0"><span>${dot(p.color)}${esc(p.label)} · <b>${eur(p.value)}</b></span></div>`).join("")}</div></div>` : none);
  if (mode() === "none") {
    // only my car: spending by kind, €/100 km and the prices paid, month by month
    const mine = lineChart([{ points: real100, color: "var(--pos)" }], { yFmt: (v) => num(v, 1) });
    const price = (cost, qty) => months.filter((m) => m[qty] > 0).map((m) => ({ t: parseDay(`${m.month}-15`), y: m[cost] / m[qty] }));
    const prices = [
      { points: price("fuel_cost", "fuel_liters"), color: "#ffb36b", label: t("legend_fuel_price") },
      { points: price("public_cost", "public_kwh"), color: "#7ee8fa", label: t("legend_public_price") },
      { points: price("home_cost", "home_kwh"), color: "#5ef0a0", label: t("legend_home_price") },
    ].filter((p) => p.points.length);
    const priceChart = prices.length ? lineChart(prices.map((p) => (p.points.length > 1 ? p : { ...p, points: [p.points[0], { ...p.points[0], t: new Date(+p.points[0].t + 86400000) }] })), { yFmt: (v) => num(v, 2) }) : "";
    return `<header class="top"><div><h1>${esc(t("nav_charts"))}${state.offline ? `<span class="offline-badge">${esc(t("offline"))}</span>` : ""}</h1></div></header>
    <div class="chips">${chip(3, t("range_3"))}${chip(12, t("range_12"))}${chip(0, t("range_all"))}</div>
    ${card(t("ch_cat"), months.length ? stackChart(months, categories()) : none,
      `<div class="legend">${categories().map((c) => `<span>${dot(c.fill)}${esc(c.label)}</span>`).join("")}</div>`)}
    ${card(t("ch_per100"), per.length > 1 ? mine : none)}
    ${kmChartsHtml(card, none, dot)}
    ${card(t("ch_prices"), priceChart || none, priceChart ? `<div class="legend">${prices.map((p) => `<span>${dot(p.color)}${esc(p.label)}</span>`).join("")}</div>` : "")}
    ${splitCard}
    ${cardStats(ov, months, hist.cards || [])}
    ${paymentHtml(ov)}`;
  }
  return `<header class="top"><div><h1>${esc(t("nav_charts"))}${state.offline ? `<span class="offline-badge">${esc(t("offline"))}</span>` : ""}</h1></div></header>
    <div class="chips">${chip(3, t("range_3"))}${chip(12, t("range_12"))}${chip(0, t("range_all"))}</div>
    ${card(t("ch_spend"), months.length ? barsChart(months, { a: { key: "reference_cost", label: ov.ref_name, fill: "rgba(255,138,128,.55)" }, b: { key: "real_cost", label: ov.title, fill: "url(#new)" } }) : none,
      `<div class="legend"><span>${dot("rgba(255,138,128,.8)")}${esc(ov.ref_name)}</span><span>${dot("var(--pos)")}${esc(ov.title)}</span></div>`)}
    ${card(t("ch_cum"), (inv > 0 ? `<div class="progress-line">${esc(t("ch_progress", { x: eur(saved), y: eur(inv), p: num((saved / inv) * 100, 0) }))}</div>` : "") + (cum || none))}
    ${card(t("ch_per100"), per.length > 1 ? per100 : none,
      `<div class="legend"><span>${dot("var(--neg)")}${esc(ov.ref_name)}</span><span>${dot("var(--pos)")}${esc(ov.title)}</span></div>`)}
    ${kmChartsHtml(card, none, dot)}
    ${splitCard}
    ${cardStats(ov, months, hist.cards || [])}
    ${paymentHtml(ov)}`;
}

// ------------------------------------------------------------- settings tab
// 051b4: one card for each part, opened one at a time; the phone remembers the last one
const FOLD_KEY = "car_costs_settings_open";
const FOLDS = [
  ["auto", "🚗", "set_auto"], ["prices", "💶", "set_prices"], ["cards", "💳", "set_cards"], ["qr", "📷", "set_qr"],
  ["alerts", "🔔", "set_alerts"], ["keys", "🔑", "set_keys"], ["phones", "📱", "set_phones"], ["adv", "🛠️", "set_adv"],
];
const openFold = () => keep(FOLD_KEY) || "auto";

function settingsHtml() {
  const { ov, cars } = state;
  const fuel = t(`fuel_${ov.ref_fuel}`);
  const pref = languagePreference();
  const admin = auth.EMBEDDED && auth.isAdmin();
  const body = {
    auto: `${cars.length > 1 ? `<section class="group glass"><div class="row"><span class="k">${esc(t("s_car"))}</span>
      <select id="car">${cars.map((c) => `<option value="${esc(c.config_entry_id)}" ${c.config_entry_id === state.entry ? "selected" : ""}>${esc(c.title)}</option>`).join("")}</select></div></section>` : ""}
    <section class="group glass"><div class="row" id="s-mode"><span class="k">${esc(t("s_mode"))}</span><span class="vv">${esc(t(`mode_${mode()}`))}</span></div>
      <div class="row"><span class="k">${esc(t("s_start"))}</span>
      <select id="start-tab">${["car", "overview", "map", "last"].map((v) => `<option value="${v}" ${(keep(START_KEY) || "car") === v ? "selected" : ""}>${esc(t(`start_${v}`))}</option>`).join("")}</select></div>
      <div class="footnote">${esc(t("s_start_note"))}</div>
      <div class="row"><span class="k">${esc(t("s_language"))}</span>
      <select id="lang"><option value="auto" ${pref === "auto" ? "selected" : ""}>${esc(t("s_auto_lang"))}</option>
      ${LANGS.map((l) => `<option value="${l}" ${pref === l ? "selected" : ""}>${LANG_NAMES[l]}</option>`).join("")}</select></div>
      ${auth.EMBEDDED ? `<a class="row" href="${auth.BASE}/config/integrations/integration/car_costs" target="_blank" rel="noopener"><span>${esc(t("s_edit_ha"))}</span><span>↗</span></a>` : ""}</section>`,
    prices: `<section class="group glass">
      <div class="row"><span class="k">${esc(t("s_power"))}</span><span class="vv">${num(ov.electricity_price, 3)}</span></div>
      ${mode() !== "none" ? `<div class="row"><span class="k">${esc(t("s_ref_fuel", { fuel }))}</span><span class="vv">${num(ov.ref_fuel_price, 3)}</span></div>` : ""}
      <div class="footnote">${esc(t("s_prices_note"))}</div>${auth.EMBEDDED ? `<a class="btn" id="s-prices-edit" href="${auth.BASE}/config/integrations/integration/car_costs" target="_top">${esc(t("s_prices_edit"))}</a><div class="footnote">${esc(t("s_prices_where"))}</div>` : ""}</section>${homePlacesBox()}`,
    cards: cardsBox(),
    qr: qrBox(),
    alerts: alertsBox(),
    keys: sourcesHtml(ov.sources, ov.coverage, keysBox()),
    phones: phoneBox(),
    adv: admin ? `<section class="group glass" id="rebuild"><h3>${esc(t("adv_title"))}</h3>
      <div class="footnote">${esc(t("adv_rebuild_text"))}</div>
      <div class="row"><button class="btn" id="rebuild-go">${esc(t("adv_rebuild_btn"))}</button></div>
      <div class="footnote">${esc(t("adv_points_text"))}</div>
      <div class="row"><button class="btn" id="points-go">${esc(t("adv_points_btn"))}</button></div></section>
    <section class="group glass reset" id="reset"><h3>${esc(t("reset_title"))}</h3>
      <div class="footnote">${esc(t("reset_text"))}</div>
      <div class="row"><span class="k">${esc(t("reset_from"))}</span><input id="reset-from" type="date"></div>
      <div class="row"><button class="btn danger" id="reset-go">${esc(t("reset_btn"))}</button></div></section>` : "",
  };
  const shown = FOLDS.filter(([id]) => body[id]?.trim());
  const now = shown.some(([id]) => id === openFold()) ? openFold() : shown[0]?.[0];
  const fold = ([id, icon, label]) => `<section class="fold glass ${id === now ? "open" : ""}" id="fold-${id}" data-fold="${id}">
    <button type="button" class="foldhead" aria-expanded="${id === now}" aria-controls="foldb-${id}"><span><span class="fi" aria-hidden="true">${icon}</span>${esc(t(label))}</span><span class="chev" aria-hidden="true">›</span></button>
    <div class="foldbody" id="foldb-${id}" ${id === now ? "" : "hidden"}>${body[id]}</div></section>`;
  return `<header class="top"><div><h1>${esc(t("nav_settings"))}${state.offline ? `<span class="offline-badge">${esc(t("offline"))}</span>` : ""}</h1></div></header>
    <nav class="chips setidx" aria-label="${esc(t("set_index"))}">${shown.map(([id, icon, label]) => `<button type="button" class="chip ${id === now ? "on" : ""}" data-foldgo="${id}">${icon} ${esc(t(label))}</button>`).join("")}</nav>
    ${shown.map(fold).join("")}
    <section class="group glass"><a class="row" id="coffee" href="https://ko-fi.com/edisonacdc" target="_blank" rel="noopener"><span>${esc(t("s_coffee"))}</span><span>↗</span></a></section>
    <section class="group glass">${auth.EMBEDDED ? "" : `<button class="row" id="logout"><span class="neg">${esc(t("s_logout"))}</span></button>`}
      <div class="row"><span class="k">${esc(t("s_version"))}</span><span class="vv">${esc(ov.version)}</span></div></section>`;
}

/** One card of Settings opened (the others closed), remembered on this phone. */
function showFold(id, { scroll = false, toggle = false } = {}) {
  const target = $(`#fold-${id}`);
  if (!target) return;
  const close = toggle && target.classList.contains("open");
  $$(".fold").forEach((f) => {
    const on = !close && f === target;
    f.classList.toggle("open", on);
    f.querySelector(".foldhead").setAttribute("aria-expanded", String(on));
    f.querySelector(".foldbody").hidden = !on;
  });
  $$(".setidx [data-foldgo]").forEach((b) => b.classList.toggle("on", !close && b.dataset.foldgo === id));
  if (!close) keep(FOLD_KEY, id);
  buzz(4);
  if (scroll) target.scrollIntoView({ block: "start", behavior: "smooth" });
}

// ------------------------------------------------------------------ render
const VIEWS = { overview: overviewHtml, car: carHtml, log: logHtml, map: mapHtml, charts: chartsHtml, settings: settingsHtml };
const LIVE = ["car", "map"];   // these keep their screen and only update what is in it

/** 0.5 rc 6: the bar: Auto · Spese · ＋ · Mappa · Registro (the charts are a part of Spese, the
 * settings the gear of each page's header); on a computer the rail on the left, with the settings. */
const BAR = [["car", "car", "nav_car"], ["overview", "pie", "nav_spend", "charts"], null, ["map", "pin", "nav_map"], ["log", "receipt", "nav_log"], ["settings", "gear", "nav_settings_short", null, true]];
function drawTabs() {
  const nav = $("#tabs");
  if (nav.firstElementChild) return;
  nav.innerHTML = BAR.map((tab) => (tab
    ? `<button type="button" data-tab="${tab[0]}"${tab[3] ? ` data-also="${tab[3]}"` : ""}${tab[4] ? ' class="rail-only"' : ""}${tab[0] === "car" ? " hidden" : ""}><span class="ic">${icon(tab[1])}</span><i data-l="${tab[2]}"></i></button>`
    : `<button type="button" id="fab" class="fab" data-l-label="add_title">${icon("plus", 28)}</button>`)).join("");
}
/** Spese: the summary and the charts. */
const spendTabs = () => `<div class="seg glass" role="tablist" aria-label="${esc(t("nav_spend"))}">${[["overview", "pie", "seg_summary"], ["charts", "bars", "nav_charts"]].map(([tab, ic, label]) => `<button type="button" role="tab" data-goto="${tab}" aria-selected="${state.tab === tab}" class="${state.tab === tab ? "on" : ""}">${icon(ic, 18)}<span>${esc(t(label))}</span></button>`).join("")}</div>`;

function labelTabs() {
  drawTabs();
  $$("[data-l]").forEach((el) => (el.textContent = t(el.dataset.l)));
  $$("[data-l-label]").forEach((el) => el.setAttribute("aria-label", t(el.dataset.lLabel)));
  const name = t("app_name");
  document.title = name;
  const splash = $("#splash b");
  if (splash) splash.textContent = name;
  document.querySelector('meta[name="apple-mobile-web-app-title"]')?.setAttribute("content", name);
}

function render() {
  if (!state.ov) return;
  if (state.tab === "settings" && typingKey()) return;  // 051b4: not under the finger
  setCurrency(state.ov.currency || "EUR");
  labelTabs();
  const y = window.scrollY;
  if (state.tab === "car" && !state.ov.has_car) state.tab = "overview";
  $('#tabs [data-tab="car"]').hidden = !state.ov.has_car;
  const screen = `${state.tab}|${state.entry}|${lang}`;
  if (!LIVE.includes(state.tab) || root.firstElementChild?.dataset.screen !== screen) {
    root.innerHTML = `<div class="view v-${state.tab}" data-screen="${esc(screen)}">${VIEWS[state.tab]()}</div>`;
  }
  if (state.tab !== "car") leaveCar();
  // 0.5 rc 6: Spese has the summary and the charts; every page's header has the gear
  const head = root.querySelector(".view > header.top");
  if (head && (state.tab === "overview" || state.tab === "charts") && !root.querySelector(".seg")) head.insertAdjacentHTML("afterend", spendTabs());
  if (head && !head.querySelector(".gear")) head.insertAdjacentHTML("beforeend", gearButton(esc(t("nav_settings")), state.tab === "settings"));
  $("#tabs").hidden = false;
  $$("#tabs [data-tab]").forEach((b) => {
    const on = b.dataset.tab === state.tab || b.dataset.also === state.tab;
    b.classList.toggle("on", on);
    if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  requestAnimationFrame(() => requestAnimationFrame(() => {
    $$(".ring .fg").forEach((c) => (c.style.strokeDashoffset = c.dataset.off));
    $$(".bar i").forEach((i) => (i.style.width = `${i.dataset.w}%`));
  }));
  loadThumbs(root);
  const inc = $("#included");
  if (inc) inc.ontoggle = () => { includedOpen = inc.open; };
  if (state.tab === "settings") { mountPhones(); mountAlerts(state.entry); mountKeys(state.entry, () => refresh({ quiet: true })); }
  if (state.tab === "car") mountCar();
  if (state.tab === "map") mountMap();
  $("#fab").style.visibility = state.perm === "view" ? "hidden" : "";
  drawBanner();
  window.scrollTo(0, y);
  hideSplash();
}

function go(tab, options = {}) {
  if (tab === "map" && options.center) setCenter(options.center);
  if (tab === state.tab) { window.scrollTo({ top: 0, behavior: "smooth" }); return; }
  buzz(5);
  if (tab === "log") { state.filter = "all"; state.q = ""; }   // the log always opens on "All"
  state.tab = tab;
  keep(LAST_TAB_KEY, tab);
  render();
  window.scrollTo(0, 0);
}

/** Forget the home charging the socket meter counted (administrators, in the panel). */
async function resetHome() {
  const from = $("#reset-from").value || null;
  const yes = await confirmDialog({ title: t("reset_q"), text: from ? t("reset_qt_from", { date: dateLabel(from) }) : t("reset_qt_all"), ok: t("reset_btn") });
  if (!yes) return;
  try {
    const removed = await auth.callWS({ type: "car_costs/reset_home", config_entry_id: state.entry, from_date: from });
    toast(t("reset_done", { kwh: num(removed.kwh, 1), cost: eur(removed.cost, 2) }));
  } catch (e) { return toast(t("save_error", { msg: errorText(e?.message || e?.code || "") })); }
  await refresh({ quiet: true });
}

/** Measured km, petrol and standby again from the recorder's history (administrators). */
async function rebuildFromHistory() {
  const yes = await confirmDialog({ title: t("adv_rebuild_q"), text: t("adv_rebuild_qt"), ok: t("adv_rebuild_btn") });
  if (!yes) return;
  try {
    const done = await auth.callWS({ type: "car_costs/rebuild_meter", config_entry_id: state.entry });
    toast(done.rebuilt ? t("adv_rebuild_done", { day: dateLabel(done.since) }) : t("adv_rebuild_none"));
  } catch (e) { return toast(t("save_error", { msg: errorText(e?.message || e?.code || "") })); }
  await refresh({ quiet: true });
}

/** Every saved charge point asked again now: state and price (administrators). */
async function refreshPoints() {
  try {
    const r = await auth.callWS({ type: "car_costs/refresh_points", config_entry_id: state.entry });
    toast(r.enabled ? t("adv_points_done", { points: r.points, prices: r.prices }) : t("adv_points_off"));
  } catch (e) { return toast(t("save_error", { msg: errorText(e?.message || e?.code || "") })); }
  await refresh({ quiet: true });
}

// ------------------------------------------------------------------ events
document.addEventListener("click", (e) => {
  const el = e.target;
  const tab = el.closest("[data-tab]");
  if (tab) return go(tab.dataset.tab);
  if (el.closest("#fab")) return openAdd();
  const settle = el.closest("[data-settle]");
  if (settle) { settle.disabled = true; return settleDouble(settle.dataset.auto, settle.dataset.other, settle.dataset.settle === "1"); }
  const act = el.closest("[data-act]");
  if (act) { const m = movements().find((x) => x.id === act.dataset.id); if (m) { buzz(5); entryAction(m, act.dataset.act); } return; }
  const goto = el.closest("[data-goto]");
  if (goto) {
    if (goto.dataset.fold) keep(FOLD_KEY, goto.dataset.fold);
    return go(goto.dataset.goto);
  }
  const open = el.closest("[data-open]");
  if (open) {
    const m = movements().find((x) => x.id === open.dataset.open);
    if (m) { buzz(5); openDetail(m); }
    return;
  }
  const filter = el.closest("[data-filter]");
  if (filter) { state.filter = filter.dataset.filter; buzz(4); return render(); }
  const range = el.closest("[data-range]");
  if (range) { state.range = Number(range.dataset.range); buzz(4); return render(); }
  const kmBy = el.closest("[data-kmby]");
  if (kmBy) { state.kmBy = kmBy.dataset.kmby; buzz(4); return render(); }
  const trip = el.closest("[data-trip]");
  if (trip) { state.openTrip = state.openTrip === trip.dataset.trip ? null : trip.dataset.trip; buzz(4); return render(); }
  const kmPer = el.closest("[data-kmper]");
  if (kmPer) { state.kmPeriod = kmPer.dataset.kmper; buzz(4); return render(); }
  const tip = el.closest("[data-tip]");
  if (tip) { const r = tip.closest(".chart")?.querySelector("[data-readout]"); if (r) r.textContent = tip.dataset.tip; return; }
  const foldGo = el.closest("[data-foldgo]");
  if (foldGo) return showFold(foldGo.dataset.foldgo, { scroll: true });
  const foldHead = el.closest(".foldhead");
  if (foldHead) return showFold(foldHead.closest(".fold").dataset.fold, { toggle: true });
  if (tapCards(el)) return;
  if (tapHomePlaces(el)) return;
  if (tapQr(el)) return;
  const where = el.closest("[data-askwhere]");
  if (where) return askWhere(where.dataset.askwhere);
  if (el.closest("#reset-go")) return resetHome();
  if (el.closest("#rebuild-go")) return rebuildFromHistory();
  if (el.closest("#points-go")) return refreshPoints();
  if (el.closest("#logout")) {
    auth.forget(); state.ov = null; state.hist = null; localStorage.removeItem(CACHE_KEY); showRequest();
  }
});
document.addEventListener("input", (e) => {
  if (e.target.id !== "search") return;
  state.q = e.target.value;
  const pos = e.target.selectionStart;
  render();
  const s = $("#search"); s.focus(); s.setSelectionRange(pos, pos);
});
document.addEventListener("change", (e) => {
  if (e.target.id === "car") {
    state.entry = e.target.value; state.ov = null; localStorage.setItem(ENTRY_KEY, state.entry); skeleton(); refresh();
  } else if (e.target.id === "lang") { setLanguage(e.target.value); render(); }
  else if (e.target.id === "start-tab") { keep(START_KEY, e.target.value); buzz(4); toast(t("s_start_saved")); }
  else changeQr(e.target);
});

// refresh when coming back to the foreground, and every minute while open
document.addEventListener("visibilitychange", () => { if (!document.hidden && state.ov) refresh({ quiet: true }); });
setInterval(() => { if (!document.hidden && state.ov && !document.body.classList.contains("lock")) refresh({ quiet: true }); }, 60000);
addEventListener("online", () => state.ov && refresh({ quiet: true }));

// pull to refresh
{
  const ptr = $("#ptr");
  let y0 = null, dy = 0;
  addEventListener("touchstart", (e) => { y0 = window.scrollY <= 0 && !document.body.classList.contains("lock") && !e.target.closest?.(".mapwrap") ? e.touches[0].clientY : null; }, { passive: true });
  addEventListener("touchmove", (e) => {
    if (y0 == null) return;
    dy = e.touches[0].clientY - y0;
    if (dy > 0) ptr.style.transform = `translate(-50%,${Math.min(dy / 2, 70) - 60}px)`;
  }, { passive: true });
  addEventListener("touchend", async () => {
    if (y0 == null) return;
    const pulled = dy > 110;
    y0 = null; dy = 0;
    if (!pulled) { ptr.style.transform = ""; return; }
    buzz(10);
    ptr.classList.add("spin"); ptr.style.transform = "translate(-50%,10px)";
    await refresh({ quiet: true });
    ptr.classList.remove("spin"); ptr.style.transform = "";
  });
}

// ------------------------------------------------------------------- start
async function begin() {
  $("#tabs").hidden = true;
  if (loadCache()) { render(); state.offline = false; }   // instant first paint, then refresh
  else skeleton();
  const ok = await refresh();
  if (!ok && state.ov && !state.offline) { state.offline = true; render(); }
}

async function start() {
  $("#tabs").hidden = true;
  labelTabs();
  if (!auth.EMBEDDED) {
    // The Home Screen icon keeps the address it was made from, code included, for ever. A phone that
    // has its token ignores any code; the code is only for a phone that has none.
    const code = auth.readLink();
    if (code && auth.hasTokens()) auth.forgetLinkInUrl();
    else if (code) return openLink(code);
  }
  if (!auth.hasTokens()) {
    if (auth.EMBEDDED) return showLink();
    const waiting = auth.savedRequest();
    if (waiting) return showWaiting(waiting);   // the app was closed while it waited
    // iPhone in Safari: the request is made by the Home Screen icon, which has its own storage.
    if (isIOS() && !standalone()) return showInstall(null, true);
    return showRequest();
  }
  return begin();
}

if (auth.EMBEDDED) document.documentElement.classList.add("embed");
startUpdates({
  language: (language) => { if (!auth.EMBEDDED) speak(language); },
  down: () => { if (state.ov && state.offline) { state.offline = false; render(); } },
  back: () => { staleMap(); if (auth.hasTokens()) refresh({ quiet: true }); },
});
// The version check (in parallel: it only acts if the files are out of date) also brings Home
// Assistant's language: a phone that does not know it yet waits for it before the first screen.
const checked = checkVersion();
if (auth.EMBEDDED || knowsHaLanguage()) start();
else checked.then(start);
