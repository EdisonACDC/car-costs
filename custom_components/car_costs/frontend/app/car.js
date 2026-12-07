/* The "Car" tab: the car as Home Assistant knows it, and the few commands that may be given.
 *
 * Inside the panel the state arrives by itself (a subscription to the car's own entities); on a
 * phone it is asked for every 30 seconds while the tab is open. A command stays "in progress" until
 * the car's entity changes, or for 60 seconds. The lock's code is only held in this field: it is
 * sent with the command and forgotten. */

import { gearButton } from "./icons.js?v=__VERSION__";
import { mapsUrl as openMaps } from "./open.js?v=__VERSION__";
import * as auth from "./auth.js?v=__VERSION__";
import { LoginRequired, ApiError } from "./auth.js?v=__VERSION__";
import { t, num, relativeDay, isoDay, clockLabel } from "./i18n.js?v=__VERSION__";
import { $, esc, buzz, toast, confirmDialog, errorText, shrinkImage } from "./ui.js?v=__VERSION__";
import { miniMap } from "./map.js?v=__VERSION__";
import { offerButtons, stationLabel } from "./qr.js?v=__VERSION__";

let ctx; // { state, relogin, go }
export function initCar(c) { ctx = c; }

const WAIT = 60000;
const POLL = 30000;
const ASK = ["unlock", "honk_flash", "charge_start", "charge_stop"];
const GROUP = {
  charge_start: "charge", charge_stop: "charge", charge_limit: "limit", climate_on: "climate", climate_off: "climate",
  window_heating_on: "window", window_heating_off: "window", lock: "lock", unlock: "lock", honk_flash: "honk", flash: "flash", refresh: "refresh",
};
const INSTANT = ["honk", "flash", "refresh"];   // buttons: no entity tells when they are done
const RING = 2 * Math.PI * 58;
const OLD_AFTER = 15 * 60000;   // what the car last told may no longer be true

let car = null, entry = "", failed = "", active = false, run = 0;
let unsubscribe = null, poller = null;
let code = "", dragging = false;
let picture = { key: "", url: "" };
const pending = new Map();    // group -> { command, before, timer }

const watched = (s, group) => JSON.stringify(
  group === "charge" ? [s.battery.switch, s.battery.state]
    : group === "limit" ? s.battery.limit?.value
      : group === "climate" ? s.climate?.on
        : group === "window" ? s.window_heating
          : [s.security.locked, s.security.lock_state]);

function done(group) {
  clearTimeout(pending.get(group)?.timer);
  pending.delete(group);
}

function receive(state) {
  car = state; failed = "";
  for (const [group, p] of pending) if (!INSTANT.includes(group) && watched(state, group) !== p.before) done(group);
  draw();
}

async function load() {
  const mine = run;
  try {
    const state = await auth.apiJson(`/api/car_costs/vehicle?config_entry_id=${encodeURIComponent(entry)}`);
    if (mine === run) receive(state);
  } catch (e) {
    if (e instanceof LoginRequired) return ctx.relogin();
    if (mine !== run) return;
    failed = e instanceof ApiError ? errorText(e.message) : t("unreachable");
    draw();
  }
}

async function watch() {
  const mine = run;
  load();
  let stop = null;
  try { stop = await auth.subscribe({ type: "car_costs/vehicle_subscribe", config_entry_id: entry }, (s) => { if (mine === run) receive(s); }); }
  catch { /* ask now and then instead */ }
  if (mine !== run) return stop?.();
  unsubscribe = stop;
  if (!stop) poller = setInterval(() => { if (!document.hidden) load(); }, POLL);
}

export function leaveCar() {
  if (!active) return;
  active = false; run++; code = ""; dragging = false;
  try { unsubscribe?.(); } catch { /* connection gone */ }
  unsubscribe = null;
  clearInterval(poller); poller = null;
}

export function mountCar() {
  if (active && entry !== ctx.state.entry) leaveCar();
  if (entry !== ctx.state.entry) { car = null; entry = ctx.state.entry; [...pending.keys()].forEach(done); }
  draw();
  if (!active) { active = true; run++; watch(); }
}
document.addEventListener("visibilitychange", () => { if (!document.hidden && active) load(); });
document.addEventListener("cc-arrival", () => { if (active) draw(); });

export const carHtml = () => `<div id="carview" class="carview"></div>`;

// ------------------------------------------------------------------ drawing
const measure = (m) => (m ? `${num(m.value, 0)} ${esc(m.unit)}` : "–");
const duration = (min) => (min >= 60 ? `${Math.floor(min / 60)} h ${min % 60} min` : `${min} min`);

function ago(iso) {
  if (!iso) return "";
  const min = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 60000));
  if (min < 1) return t("car_updated_now");
  if (min < 60) return t("car_updated_min", { n: min });
  if (min < 48 * 60) return t("car_updated_h", { n: Math.floor(min / 60) });
  return t("car_updated_on", { date: relativeDay(isoDay(new Date(iso))) });
}

const has = (command) => car.can_control && car.commands.includes(command);

function button(command, label, { cls = "ghost", value } = {}) {
  if (!has(command)) return "";
  const p = pending.get(GROUP[command]);
  const mine = p?.command === command;
  return `<button class="btn ${cls} ${mine ? "busy" : ""}" data-cmd="${command}" ${value !== undefined ? `data-value="${value}"` : ""} ${p ? "disabled" : ""}>${esc(mine ? t("car_busy") : label)}</button>`;
}
const buttons = (...list) => {
  const shown = list.filter(Boolean);
  return shown.length ? `<div class="btns ${shown.length > 1 ? "two" : ""}">${shown.join("")}</div>` : "";
};

function headHtml() {
  const edit = auth.EMBEDDED ? `<label class="chip photo-chip">📷 ${esc(t("car_photo"))}<input class="vh" id="car-photo" type="file" accept="image/*"></label>
    ${car.has_photo ? `<button class="chip photo-chip" data-photo="remove">${esc(t("photo_remove"))}</button>` : ""}` : "";
  return `<section class="car-head glass">
    <div class="car-picture" id="car-picture">${car.has_image && picture.url ? `<img alt="" src="${picture.url}">` : "<span>🚙</span>"}</div>
    <div class="car-title"><div><h1>${esc(car.name)}</h1><div class="muted">${esc([car.device !== car.name ? car.device : "", ago(car.updated)].filter(Boolean).join(" · "))}</div></div>
      <div class="car-acts">${has("refresh") ? `<button class="avatar glass ${pending.has("refresh") ? "turning" : ""}" data-cmd="refresh" aria-label="${esc(t("car_refresh"))}" title="${esc(t("car_refresh"))}"><span>↻</span></button>` : ""}${gearButton(esc(t("nav_settings")))}</div></div>
    ${edit ? `<div class="chips">${edit}</div>` : ""}</section>`;
}

/** 051: the car's own integration (MySkoda, …) not connected: said, instead of the battery
 * and the picture going away without a word. */
function linkHtml() {
  const l = car.link;
  if (!l) return "";
  const text = l.reason === "auth"
    ? t(l.maker ? "car_link_auth" : "car_link_auth_plain", { name: l.integration, maker: l.maker })
    : t("car_link_down", { name: l.integration });
  return `<div class="note warn carlink" id="car-link" role="status">⚠️ ${esc(text)}</div>`;
}

function batteryHtml() {
  const b = car.battery;
  if (b.level == null && !b.state) return "";
  const level = b.level ?? 0;
  const limit = b.limit?.value;
  // a short line across the ring where charging will stop
  const tick = limit == null ? "" : (() => {
    const a = (limit / 100) * 2 * Math.PI;
    const p = (r) => `${(70 + r * Math.cos(a)).toFixed(1)} ${(70 + r * Math.sin(a)).toFixed(1)}`;
    return `<path class="limit-line" d="M${p(49)} L${p(68)}" stroke="var(--gold)" stroke-width="3" stroke-linecap="round" fill="none"/>`;
  })();
  const charging = b.state === "charging";
  const facts = [
    b.power_kw != null && charging && [t("car_power"), `${num(b.power_kw, 1)} kW`],
    b.remaining_min != null && b.remaining_min > 0 && [t("car_remaining"), duration(b.remaining_min)],
    b.end && [t("car_end"), clockLabel(b.end)],
    car.range.electric && [t("car_range_electric"), measure(car.range.electric)],
  ].filter(Boolean);
  const slider = b.limit && has("charge_limit") ? `<label class="limit"><span>${esc(t("car_limit"))}: <b id="limit-value">${num(limit, 0)} %</b>${pending.has("limit") ? ` · ${esc(t("car_busy"))}` : ""}</span>
      <input id="car-limit" type="range" min="${b.limit.min}" max="${b.limit.max}" step="${b.limit.step}" value="${limit}" ${pending.has("limit") ? "disabled" : ""}></label>`
    : b.limit ? `<div class="muted">${esc(t("car_limit"))}: ${num(limit, 0)} %</div>` : "";
  return `<section class="card glass ${charging ? "charging" : ""}" id="card-battery"><div class="lbl">🔋 ${esc(t("car_battery"))}</div>
    <div class="battery"><div class="gauge"><svg width="140" height="140" viewBox="0 0 140 140"><g transform="rotate(-90 70 70)">
        <circle cx="70" cy="70" r="58" fill="none" class="ring-track" stroke-width="13"/>
        <circle class="level" cx="70" cy="70" r="58" fill="none" stroke="var(--pos)" stroke-width="13" stroke-linecap="round" stroke-dasharray="${RING.toFixed(1)}" stroke-dashoffset="${(RING * (1 - level / 100)).toFixed(1)}"/>
        ${tick}</g></svg><div class="c"><b>${b.level == null ? "–" : `${num(level, 0)}%`}</b>${charging ? '<span class="bolt">⚡</span>' : ""}</div></div>
      <div class="facts">${b.state ? `<div class="state s-${b.state}">${esc(t(`car_state_${b.state}`))}</div>` : ""}
        ${facts.map(([k, v]) => `<div><span>${esc(k)}</span><b>${v}</b></div>`).join("")}</div></div>
    ${buttons(button("charge_start", t("car_charge_start"), { cls: "" }), button("charge_stop", t("car_charge_stop")))}
    ${slider}</section>`;
}

function rangeHtml() {
  const r = car.range;
  if (!r.electric && !r.fuel && !r.total && r.fuel_level == null) return "";
  const tile = (icon, label, m) => (m ? `<div><div class="ic">${icon}</div><b>${measure(m)}</b><span>${esc(label)}</span></div>` : "");
  return `<section class="card glass" id="card-range"><div class="lbl">🛣️ ${esc(t("car_range"))}</div>
    <div class="ranges">${tile("⚡", t("car_electric"), r.electric)}${tile("⛽", t("car_petrol"), r.fuel)}${tile("Σ", t("car_total"), r.total)}</div>
    ${r.fuel_level == null ? "" : `<div class="fuelbar"><span>${esc(t("car_fuel_level"))}</span><b>${num(r.fuel_level, 0)} %</b><div class="bar"><i style="width:${Math.max(0, Math.min(100, r.fuel_level))}%;background:linear-gradient(90deg,#ffb36b,var(--gold))"></i></div></div>`}</section>`;
}

function climateHtml() {
  const c = car.climate, outside = car.outside_temperature, window = car.window_heating;
  if (!c && window == null && !outside) return "";
  const rows = [
    c && [t("car_climate_state"), t(c.on ? "car_on" : "car_off")],
    c?.target != null && [t("car_target"), `${num(c.target, 1)} °C`],
    c?.current != null && [t("car_inside"), `${num(c.current, 1)} °C`],
    outside && [t("car_outside"), `${num(outside.value, 1)} ${esc(outside.unit)}`],
    window != null && [t("car_window"), t(window ? "car_on" : "car_off")],
  ].filter(Boolean);
  return `<section class="card glass ${c?.on ? "warming" : ""}" id="card-climate"><div class="lbl">❄️ ${esc(t("car_climate"))}</div>
    <div class="facts wide">${rows.map(([k, v]) => `<div><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("")}</div>
    ${c ? buttons(button("climate_on", t("car_climate_on"), { cls: "" }), button("climate_off", t("car_climate_off"))) : ""}
    ${window ? buttons(button("window_heating_off", t("car_window_off"))) : buttons(button("window_heating_on", t("car_window_on")))}</section>`;
}

const isOld = (iso) => !!iso && Date.now() - new Date(iso).getTime() > OLD_AFTER;
/** Whole minutes until the car may be woken again. */
const waitMinutes = (iso) => (iso ? Math.max(0, Math.ceil((new Date(iso).getTime() - Date.now()) / 60000)) : 0);
const timeOf = (iso) => {
  const d = new Date(iso), day = isoDay(d);
  return day === isoDay(new Date()) ? clockLabel(iso) : `${clockLabel(iso)} · ${relativeDay(day)}`;
};

/** "Data of 09:59", and when that is old: say so, with the button that wakes the car. */
function ageHtml(s) {
  if (!s.data_at || (s.locked == null && !s.openings)) return "";
  const at = `<div class="muted" id="data-at">${esc(t("car_data_at", { time: timeOf(s.data_at) }))}</div>`;
  if (!isOld(s.data_at)) return at;
  const wait = waitMinutes(s.refresh_at), p = pending.get("refresh");
  const wake = has("refresh") ? `<button class="btn ghost" id="wake" data-cmd="refresh" ${wait || p ? "disabled" : ""}>${esc(p ? t("car_busy") : wait ? t("car_wake_in", { n: wait }) : t("car_wake"))}</button>` : "";
  return `${at}<div class="note warn" id="data-old">${esc(t("car_data_old"))}${wake ? `<div class="btns">${wake}</div>` : ""}</div>`;
}
/** What of the card changes with time alone. */
const aging = () => (car ? `${isOld(car.security.data_at)}|${waitMinutes(car.security.refresh_at)}` : "");
let aged = "";
setInterval(() => { if (active && car && !document.hidden && aging() !== aged) draw(); }, 5000);

function securityHtml() {
  const s = car.security;
  if (s.locked == null && !s.openings && !has("honk_flash") && !has("flash")) return "";
  const big = s.locked == null ? "" : `<div class="lockstate ${s.locked ? "locked" : "unlocked"}"><span>${s.locked ? "🔒" : "🔓"}</span><b>${esc(t(s.locked ? "car_locked" : "car_unlocked"))}</b></div>`;
  const items = s.open_items || s.open.map((name) => ({ name, kind: "other" }));
  const open = items.length ? `<ul class="openlist">${items.map((o) => `<li>⚠️ ${esc(t(`car_open_${o.kind}`, { name: o.name }))}</li>`).join("")}</ul>`
    : s.openings ? `<div class="muted allshut">✓ ${esc(t("car_all_closed"))}</div>` : "";
  const field = s.needs_code && (has("lock") || has("unlock")) ? `<div class="field"><label for="car-code">${esc(t("car_code"))}</label>
    <input id="car-code" type="password" inputmode="numeric" autocomplete="off" maxlength="32" value="${esc(code)}"><div class="hint">${esc(t("car_code_hint"))}</div></div>` : "";
  return `<section class="card glass" id="card-security"><div class="lbl">🛡️ ${esc(t("car_security"))}</div>${big}${open}${ageHtml(s)}${field}
    ${buttons(button("lock", t("car_lock"), { cls: "" }), button("unlock", t("car_unlock"), { cls: "danger" }))}
    ${buttons(button("honk_flash", t("car_honk")), button("flash", t("car_flash")))}</section>`;
}

/** The maps app chosen on this phone (0.5 rc 4; else Apple's on Apple's devices, Google's on the
 * others). Only the coordinates go along. */
const mapsUrl = (l) => openMaps(l.lat, l.lon, { nav: false });

/** Where the car is, and of when that is: the car usually tells only where it was parked. */
function positionHtml() {
  const l = car.location;
  if (!l) return "";
  const away = !l.home && l.km_home != null ? t("car_from_home", { km: num(l.km_home, 1) }) : "";
  const place = l.home ? t("car_at_home") : l.address || away || l.state;
  const driving = l.status === "driving";
  const when = l.at ? t(driving ? "car_driving" : l.status === "last" ? "car_last_park" : "car_parked", { time: timeOf(l.at) }) : "";
  const title = driving && when ? when : place;
  const sub = (driving && when ? [place] : [when, l.address ? away : ""]).filter(Boolean).join(" · ");
  const stale = !l.stale ? "" : `<div class="note warn" id="position-stale">${esc(l.brand ? t("car_pos_stale", { brand: l.brand }) : t("car_pos_stale_car"))}</div>`;
  const wait = waitMinutes(car.security.refresh_at), p = pending.get("refresh");
  const ask = has("refresh") ? `<button class="btn ghost" id="position-refresh" data-cmd="refresh" ${wait || p ? "disabled" : ""}>${esc(p ? t("car_busy") : wait ? t("car_pos_in", { n: wait }) : t("car_pos_refresh"))}</button>` : "";
  const out = l.lat == null ? "" : `<a class="btn ghost" id="position-maps" target="_blank" rel="noopener" href="${mapsUrl(l)}">🗺️ ${esc(t("car_pos_maps"))}</a>`;
  const a = ctx.state.arrival;
  const pay = a && a.via === "car" && a.qr?.length && !l.home
    ? `<div class="paycar" id="car-pay"><div class="lbl">${esc(t("qr_at_station", { station: stationLabel(a.station) }))}</div>${offerButtons(a)}</div>` : "";
  return `<section class="card glass" id="card-position"><div class="lbl">📍 ${esc(t("car_position"))}</div>${pay}
    ${l.lat == null ? "" : '<div class="minimap" id="minimap"></div>'}
    <button class="row wherebtn" data-where><span class="m"><span class="t" id="where">${esc(title)}</span>${sub ? `<span class="d" id="where-when">${esc(sub)}</span>` : ""}<span class="d">${esc(t("car_open_map"))}</span></span><span>›</span></button>
    ${stale}${ask || out ? `<div class="btns ${ask && out ? "two" : ""}">${ask}${out}</div>` : ""}</section>`;
}

function activityHtml() {
  if (!car.activity?.length) return "";
  const line = (a) => {
    const d = new Date(a.at);
    return `${esc(relativeDay(isoDay(d)))} ${esc(clockLabel(a.at))} · ${esc(a.who)} · ${esc(t(`act_${a.what}`))}${a.detail ? ` (${esc(a.detail)})` : ""}${a.result === "failed" ? ` · ✕` : ""}`;
  };
  return `<details class="included glass" id="activity"><summary>${esc(t("car_activity"))}</summary><div class="small-log">${car.activity.map(line).join("<br>")}</div></details>`;
}

function draw() {
  const el = $("#carview");
  if (!el || dragging) return;
  if (!car || entry !== ctx.state.entry) {
    el.innerHTML = failed ? `<div class="empty">${esc(failed)}<div class="btns"><button class="btn ghost" data-again>${esc(t("retry"))}</button></div></div>`
      : `<div class="skeleton"><div class="sk" style="height:180px"></div><div class="sk" style="height:220px;margin-top:14px"></div></div>`;
    el.onclick = (e) => { if (e.target.closest("[data-again]")) load(); };
    return;
  }
  aged = aging();
  const focused = document.activeElement?.id === "car-code";
  const activityOpen = $("#activity", el)?.open;
  el.innerHTML = `${headHtml()}${linkHtml()}${car.can_control ? "" : `<div class="note readonly">${esc(t("car_readonly"))}</div>`}
    ${batteryHtml()}${rangeHtml()}${climateHtml()}${securityHtml()}${positionHtml()}${activityHtml()}`;
  if (activityOpen) $("#activity", el).open = true;
  const field = $("#car-code", el);
  if (field && focused) { field.focus(); field.setSelectionRange(code.length, code.length); }
  bind(el);
  const slot = $("#minimap", el);
  if (slot) miniMap(slot, car.location).catch(() => slot.remove());
  loadPicture();
}

async function loadPicture() {
  if (!car.has_image) return;
  const key = `${entry}|${car.image_version}`;
  if (picture.key === key) return;
  picture = { key, url: picture.url };
  try {
    const res = await auth.api(`/api/car_costs/vehicle/image?config_entry_id=${encodeURIComponent(entry)}`);
    if (!res.ok) return;
    const old = picture.url;
    picture = { key, url: URL.createObjectURL(await res.blob()) };
    const box = $("#car-picture");
    if (box) box.innerHTML = `<img alt="" src="${picture.url}">`;
    if (old) URL.revokeObjectURL(old);
  } catch { picture = { key: "", url: "" }; }
}

// ------------------------------------------------------------------ actions
function bind(el) {
  el.onclick = (e) => {
    const command = e.target.closest("[data-cmd]");
    if (command) return send(command.dataset.cmd);
    if (e.target.closest("[data-where]") || e.target.closest("#minimap")) return ctx.go("map", { center: "car" });
    if (e.target.closest("[data-photo=remove]")) return removePhoto();
  };
  el.oninput = (e) => {
    if (e.target.id === "car-code") code = e.target.value;
    if (e.target.id === "car-limit") { dragging = true; $("#limit-value", el).textContent = `${num(Number(e.target.value), 0)} %`; }
  };
  el.onchange = (e) => {
    if (e.target.id === "car-limit") { dragging = false; send("charge_limit", Number(e.target.value)); }
    if (e.target.id === "car-photo" && e.target.files[0]) uploadPhoto(e.target.files[0]);
  };
}

async function send(command, value) {
  const group = GROUP[command];
  if (!car || pending.has(group)) return;
  const secret = car.security.needs_code && group === "lock" ? code.trim() : "";
  if (car.security.needs_code && group === "lock" && !secret) { toast(t("car_need_code")); $("#car-code")?.focus(); return; }
  buzz(8);
  if (ASK.includes(command)) {
    const yes = await confirmDialog({ title: t(`car_q_${command}`), text: t(`car_qt_${command}`, { name: car.name }), ok: t("car_yes"), danger: command === "unlock" });
    if (!yes) return;
  }
  if (group === "lock") code = "";
  const mine = run;
  pending.set(group, {
    command, before: watched(car, group),
    timer: setTimeout(() => { done(group); if (!INSTANT.includes(group)) toast(t("car_no_change")); draw(); }, WAIT),
  });
  draw();
  try {
    const res = await auth.apiJson("/api/car_costs/vehicle/command", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config_entry_id: entry, command, ...(value !== undefined ? { value } : {}), ...(secret ? { code: secret } : {}) }),
    });
    if (INSTANT.includes(group)) { done(group); toast(t("car_done")); } else if (res.status === "sent") toast(t("car_sent"));
    if (mine === run) { load(); if (!unsubscribe) [4000, 12000, 25000].forEach((ms) => setTimeout(() => { if (mine === run && (pending.size || command === "refresh")) load(); }, ms)); }
  } catch (e) {
    done(group);
    if (e instanceof LoginRequired) return ctx.relogin();
    const reason = e instanceof ApiError ? e.body?.error || e.message : "";
    const known = reason ? errorText(reason) : t("unreachable");
    const detail = auth.EMBEDDED && e.body?.message && e.body.message !== reason ? ` (${e.body.message})` : "";
    buzz([20, 30, 20]);
    toast(t("car_failed", { msg: `${known}${detail}` }));
  }
  draw();
}

async function uploadPhoto(file) {
  try {
    const fd = new FormData();
    fd.append("file", await shrinkImage(file), "car.jpg");
    const res = await auth.api(`/api/car_costs/vehicle/photo/${encodeURIComponent(entry)}`, { method: "POST", body: fd });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).message || `HTTP ${res.status}`);
    toast(t("saved_toast"));
  } catch (e) { toast(t("save_error", { msg: e.message })); }
  load();
}
async function removePhoto() {
  try { await auth.api(`/api/car_costs/vehicle/photo/${encodeURIComponent(entry)}`, { method: "DELETE" }); }
  catch (e) { toast(t("save_error", { msg: e.message })); }
  picture = { key: "", url: "" };
  load();
}

