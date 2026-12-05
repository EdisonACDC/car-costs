/* The QR codes of charging stations.
 *
 * When the car is parked at a station (or the phone is there, if its position was allowed), a banner
 * proposes to scan the station's QR: one tap opens the camera inside the app, the QR is read
 * (BarcodeDetector where there is one, else the bundled jsQR: iPhone) and kept on that station.
 * Afterwards "⚡ Start and pay" opens the saved link in the phone's browser: the operator's own page.
 * Car Costs never pays and never sees a card.
 *
 * Fake QR stickers are a known scam: only https links, the domain is always shown, and an unknown
 * domain, a link without the station's ID or another domain than the one saved are asked first
 * (Home Assistant decides, charge_qr.py). The links stay in Home Assistant. */

import * as auth from "./auth.js?v=__VERSION__";
import { LoginRequired } from "./auth.js?v=__VERSION__";
import { t, shortDate } from "./i18n.js?v=__VERSION__";
import { $, esc, buzz, toast, openSheet, confirmDialog, errorText } from "./ui.js?v=__VERSION__";
import { myPosition } from "./locate.js?v=__VERSION__";

let ctx; // { state, refresh, relogin }
export function initQr(c) { ctx = c; }

const LATER_KEY = "car_costs_qr_later";   // "not now" for a station, until the next day
const ASK_EVERY = 55000;
let arrival = null, askedAt = 0, asking = null;

const store = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { /* blocked */ } return null; };
const today = () => new Date().toISOString().slice(0, 10);
const canEdit = () => ctx.state.perm === "edit";
export const stationLabel = (s) => s?.short || s?.name || s?.operator || t("qr_station");

// ------------------------------------------------------------------ arrival
/** The phone's position only when its user already allowed it: never a question by itself. */
async function phoneSpot() {
  try {
    const p = await navigator.permissions?.query({ name: "geolocation" });
    if (p?.state !== "granted") return null;
  } catch { return null; }
  return myPosition(5000);
}

/** Ask Home Assistant whether the car (or the phone) is at a charging station. */
export function lookArrival({ force = false } = {}) {
  if (!ctx.state.entry) return Promise.resolve(arrival);
  if (asking) return asking;
  if (!force && Date.now() - askedAt < ASK_EVERY) { drawBanner(); return Promise.resolve(arrival); }
  asking = (async () => {
    const q = new URLSearchParams({ config_entry_id: ctx.state.entry });
    const spot = await phoneSpot();
    if (spot) { q.set("lat", spot.latitude); q.set("lon", spot.longitude); }
    try {
      const body = await auth.apiJson(`/api/car_costs/arrival?${q}`);
      arrival = body.arrival || null;
      askedAt = Date.now();
    } catch { /* what is known stays */ }
    ctx.state.arrival = arrival;
    drawBanner();
    document.dispatchEvent(new CustomEvent("cc-arrival"));
    return arrival;
  })().finally(() => { asking = null; });
  return asking;
}

/** Opened from the arrival notice: the camera for the station the car is at. */
export async function scanFromNotice() {
  const found = await lookArrival({ force: true });
  if (!canEdit()) return;
  if (!found) return toast(t("qr_no_station"));
  openScanner(found.station);
}

function laterFor(station) {
  try { return JSON.parse(store(LATER_KEY) || "{}")[station.id] === today(); } catch { return false; }
}

/** The banner: "scan the QR" on every tab; "start and pay" on the overview (the Car card and the
 * map have their own button). */
export function drawBanner() {
  let el = $("#arrival");
  if (!el) {
    el = document.createElement("div");
    el.id = "arrival";
    el.hidden = true;
    document.body.append(el);
    el.addEventListener("click", (e) => {
      if (e.target.closest("[data-later]")) {
        buzz(4);
        let later = {};
        try { later = JSON.parse(store(LATER_KEY) || "{}"); } catch { /* new */ }
        later[arrival.station.id] = today();
        store(LATER_KEY, JSON.stringify(later));
        el.hidden = true;
        return;
      }
      if (e.target.closest("[data-scan]")) { buzz(8); openScanner(arrival.station); }
    });
  }
  const a = arrival;
  const show = !!a && ctx.state.ov && !$("#ask") && !laterFor(a.station)
    && (a.propose_scan ? canEdit() : a.qr.length > 0 && ctx.state.tab === "overview");
  el.hidden = !show;
  if (!show) { el.innerHTML = ""; return; }
  const name = stationLabel(a.station);
  el.className = "arrival glass";
  el.innerHTML = a.propose_scan
    ? `<button type="button" class="arrival-go" data-scan id="arrival-scan"><b>${esc(t("qr_arrival", { station: name }))}</b><span>📷 ${esc(t("qr_arrival_scan"))}</span></button>
      <button type="button" class="arrival-x" data-later aria-label="${esc(t("qr_later"))}">✕</button>`
    : `<div class="arrival-go"><b>${esc(t("qr_arrival_pay", { station: name }))}</b>${payButtons(a.qr)}</div>
      <button type="button" class="arrival-x" data-later aria-label="${esc(t("qr_later"))}">✕</button>`;
}

// ------------------------------------------------------------- start and pay
/** "⚡ Start and pay" for each saved charge point, with the domain it goes to. */
export function payButtons(codes, { small = false } = {}) {
  codes = (codes || []).filter((q) => /^https:\/\//i.test(q.url || ""));   // Home Assistant keeps only these
  if (!codes.length) return "";
  const many = codes.length > 1;
  return `<div class="paybtns">${codes.map((q) => `<a class="btn pay ${small ? "small" : ""}" data-pay="${esc(q.id)}" href="${esc(q.url)}" target="_blank" rel="noopener noreferrer">⚡ ${esc(t("qr_start_pay"))}${many && q.point ? ` · ${esc(q.point)}` : ""}</a>`).join("")}
    <div class="paydomain">🔒 ${esc([...new Set(codes.map((q) => q.domain))].join(" · "))}</div></div>`;
}

// ------------------------------------------------------------------ camera
let reading = null;   // the scanner that is open: { stop }

async function decoder() {
  if ("BarcodeDetector" in window) {
    try {
      if ((await window.BarcodeDetector.getSupportedFormats()).includes("qr_code")) {
        const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
        return async (canvas) => (await detector.detect(canvas))[0]?.rawValue || null;
      }
    } catch { /* not usable here */ }
  }
  if (!self.jsQR) await import("./vendor/jsQR.js?v=__VERSION__");
  return async (canvas) => {
    const c = canvas.getContext("2d", { willReadFrequently: true });
    const img = c.getImageData(0, 0, canvas.width, canvas.height);
    return self.jsQR(img.data, img.width, img.height, { inversionAttempts: "attemptBoth" })?.data || null;
  };
}

/** Draw an image or a video frame, at most 800 px wide. */
function frame(canvas, source, w, h) {
  const scale = Math.min(1, 800 / Math.max(w, h));
  canvas.width = Math.max(1, Math.round(w * scale));
  canvas.height = Math.max(1, Math.round(h * scale));
  canvas.getContext("2d", { willReadFrequently: true }).drawImage(source, 0, 0, canvas.width, canvas.height);
  return canvas;
}

/** The camera inside the app, for one station. */
export function openScanner(station) {
  if (!station) return;
  reading?.stop();
  const sheet = openSheet(`<h2>📷 ${esc(t("qr_scan_title"))}</h2><p class="muted" id="qr-station">${esc(stationLabel(station))}</p>
    <div class="scanbox"><video id="qr-video" playsinline muted autoplay></video><div class="scanframe"></div></div>
    <p class="note" id="qr-hint">${esc(t("qr_scan_hint"))}</p>
    <div class="btns" id="qr-start-wrap" hidden><button class="btn" type="button" id="qr-start">📷 ${esc(t("qr_open_camera"))}</button></div>
    <div class="btns two"><button class="btn ghost" type="button" id="qr-torch" hidden>🔦 ${esc(t("qr_torch"))}</button>
      <label class="btn ghost" id="qr-photo">🖼️ ${esc(t("qr_photo"))}<input type="file" accept="image/*" hidden></label></div>
    <p class="footnote">${esc(t("qr_private"))}</p>`, { onClose: () => { stop(); if (reading?.sheet === sheet) reading = null; } });
  const video = $("#qr-video", sheet.el), hint = $("#qr-hint", sheet.el), canvas = document.createElement("canvas");
  let stream = null, timer = null, done = false, busy = false, read = null, torch = false, refused = "";
  const say = (text, warn = false) => { hint.textContent = text; hint.classList.toggle("warn", warn); };
  /** The camera off (the sheet may stay, to read again). */
  function stop() {
    clearInterval(timer); timer = null;
    stream?.getTracks().forEach((tr) => tr.stop()); stream = null;
  }
  reading = { stop: () => { stop(); sheet.close(); }, sheet };

  async function found(text) {
    if (done || text === refused) return;   // the same refused QR is not said again
    done = true;
    stop();
    buzz([12, 40, 12]);
    const kept = await keep(station, text, sheet);
    if (!kept) { refused = text; done = false; startCamera(); }
  }

  async function startCamera() {
    if (!navigator.mediaDevices?.getUserMedia) { say(t(window.isSecureContext ? "qr_no_camera" : "qr_need_https"), true); return; }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false });
    } catch (e) {
      // iPhone opens the camera only after a tap: one more, here
      $("#qr-start-wrap", sheet.el).hidden = false;
      say(t(e?.name === "NotAllowedError" ? "qr_camera_tap" : "qr_no_camera"), e?.name !== "NotAllowedError");
      return;
    }
    if (!reading || reading.sheet !== sheet) return stop();
    $("#qr-start-wrap", sheet.el).hidden = true;
    video.srcObject = stream;
    await video.play().catch(() => {});
    const track = stream.getVideoTracks()[0];
    try { $("#qr-torch", sheet.el).hidden = !track?.getCapabilities?.().torch; } catch { /* not told */ }
    read ||= await decoder();
    timer = setInterval(async () => {
      if (busy || done || !video.videoWidth) return;
      busy = true;
      try {
        const text = await read(frame(canvas, video, video.videoWidth, video.videoHeight));
        if (text) await found(text);
      } catch { /* the next frame */ }
      busy = false;
    }, 200);
  }

  $("#qr-start", sheet.el).onclick = () => { buzz(5); startCamera(); };
  $("#qr-torch", sheet.el).onclick = async () => {
    const track = stream?.getVideoTracks()[0];
    if (!track) return;
    torch = !torch;
    try { await track.applyConstraints({ advanced: [{ torch }] }); } catch { torch = false; }
    $("#qr-torch", sheet.el).classList.toggle("on", torch);
  };
  $("#qr-photo input", sheet.el).onchange = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    try {
      const bitmap = await createImageBitmap(file);
      read ||= await decoder();
      const text = await read(frame(canvas, bitmap, bitmap.width, bitmap.height));
      bitmap.close?.();
      if (text) return found(text);
    } catch { /* not an image */ }
    say(t("qr_not_found"), true);
  };
  startCamera();
}

// ------------------------------------------------------------------ keeping it
async function save(station, url, confirm) {
  const body = {
    config_entry_id: ctx.state.entry, url, confirm,
    station_id: String(station.id), station_name: station.name || null, operator: station.operator || null, address: station.address || null,
    latitude: station.lat ?? null, longitude: station.lon ?? null, evse: (station.evse || []).filter(Boolean).slice(0, 40),
  };
  const res = await auth.apiJson("/api/services/car_costs/save_charge_qr?return_response", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  return res.service_response || res;
}

/** What was read: saved at once when it is fine, asked when something looks odd. false: scan again. */
async function keep(station, text, sheet) {
  const url = String(text || "").trim();
  const hint = $("#qr-hint", sheet.el);
  if (!/^https:\/\//i.test(url)) {
    toast(t("qr_only_https"));
    if (hint) { hint.textContent = t("qr_only_https"); hint.classList.add("warn"); }
    return false;
  }
  let answer;
  try { answer = await save(station, url, false); } catch (e) {
    if (e instanceof LoginRequired) { sheet.close(); ctx.relogin(); return true; }
    toast(t("save_error", { msg: errorText(e.message) }));
    return false;
  }
  if (answer.status === "refused") { toast(t("qr_only_https")); return false; }
  if (answer.status === "check") {
    const yes = await confirmDialog({
      title: answer.old_domain ? t("qr_other_domain_title") : t("qr_check_title"),
      text: checkText(answer),
      ok: answer.old_domain ? t("qr_replace") : t("qr_save_anyway"),
    });
    if (!yes) { sheet.close(); return true; }
    try { answer = await save(station, url, true); } catch (e) { toast(t("save_error", { msg: errorText(e.message) })); return false; }
  }
  if (answer.status !== "saved") return false;
  sheet.close();
  const q = answer.qr;
  toast(`${t("qr_saved")} · ${q.domain}${q.point ? ` · ${t("qr_point", { n: q.point })}` : ""}`);
  arrival = null; askedAt = 0;
  await ctx.refresh({ quiet: true });
  lookArrival({ force: true });
  return true;
}

function checkText(answer) {
  const c = answer.check;
  const lines = [t("qr_domain_is", { domain: c.domain })];
  if (answer.old_domain) lines.push(t("qr_other_domain", { old: answer.old_domain, domain: c.domain }));
  if (c.warn.length) lines.push(t("qr_sticker"));
  for (const w of c.warn) lines.push(t(`qr_warn_${w}`));
  return lines.join("\n\n");
}

// ------------------------------------------------------------------ settings
const fmtDay = (iso) => { try { return shortDate(iso.slice(0, 10)); } catch { return iso.slice(0, 10); } };

/** Settings: the options and the QR codes saved, with Remove / Scan again. */
export function qrBox() {
  const ov = ctx.state.ov;
  const codes = ov.charge_qr || [];
  const o = ov.charge_qr_options || { propose_scan: true, notify_arrival: true, radius_m: 50 };
  const edit = canEdit();
  const sw = (id, on, label) => `<div class="row"><label class="k" for="${id}">${esc(label)}</label><label class="switch"><input type="checkbox" id="${id}" ${on ? "checked" : ""} ${edit ? "" : "disabled"}></label></div>`;
  const row = (q) => `<div class="qrrow" data-qr="${esc(q.id)}"><div class="m"><span class="t">${esc(q.name || q.operator || t("qr_station"))}${q.point ? ` · ${esc(t("qr_point", { n: q.point }))}` : ""}</span>
      <span class="d">🔒 ${esc(q.domain)}${q.warned ? " · ⚠️" : ""} · ${esc(t("qr_saved_on", { date: fmtDay(q.saved) }))}</span></div>
      ${edit ? `<div class="btns two"><button class="btn ghost small" type="button" data-qr-again="${esc(q.id)}">📷 ${esc(t("qr_scan_again"))}</button><button class="btn danger small" type="button" data-qr-remove="${esc(q.id)}">${esc(t("qr_remove"))}</button></div>` : ""}</div>`;
  return `<section class="group glass" id="qrbox"><h3>${esc(t("qr_title"))}</h3>
    ${sw("qr-propose", o.propose_scan, t("qr_opt_propose"))}
    ${sw("qr-notify", o.notify_arrival, t("qr_opt_notify"))}
    <div class="row"><span class="k">${esc(t("qr_opt_radius"))}</span><input id="qr-radius" type="number" inputmode="numeric" min="20" max="300" step="5" value="${esc(o.radius_m)}" ${edit ? "" : "disabled"}></div>
    <h3 class="sub">${esc(t("qr_saved_title"))}</h3>
    ${codes.length ? codes.map(row).join("") : `<div class="footnote">${esc(t("qr_none"))}</div>`}
    <div class="footnote">${esc(t("qr_private"))}</div></section>`;
}

async function setOptions(data) {
  try {
    await auth.apiJson("/api/services/car_costs/set_charge_qr_options", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ config_entry_id: ctx.state.entry, ...data }),
    });
  } catch (e) {
    if (e instanceof LoginRequired) return ctx.relogin();
    toast(t("save_error", { msg: errorText(e.message) }));
  }
  buzz(5);
  askedAt = 0;
  await ctx.refresh({ quiet: true });
}

async function removeQr(q) {
  const yes = await confirmDialog({ title: t("qr_remove_q"), text: `${q.name || ""} · ${q.domain}`, ok: t("qr_remove") });
  if (!yes) return;
  try {
    await auth.apiJson("/api/services/car_costs/remove_charge_qr", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ config_entry_id: ctx.state.entry, qr_id: q.id }),
    });
  } catch (e) {
    if (e instanceof LoginRequired) return ctx.relogin();
    return toast(t("save_error", { msg: errorText(e.message) }));
  }
  toast(t("qr_removed"));
  askedAt = 0;
  await ctx.refresh({ quiet: true });
}

/** Clicks and changes of the settings box; true when one was handled. */
export function tapQr(el) {
  const again = el.closest("[data-qr-again]");
  const remove = el.closest("[data-qr-remove]");
  const q = (ctx.state.ov?.charge_qr || []).find((x) => x.id === (again || remove)?.dataset[again ? "qrAgain" : "qrRemove"]);
  if (again && q) { openScanner({ id: q.station || `qr${q.id}`, name: q.name, operator: q.operator, address: q.address, lat: q.lat, lon: q.lon, evse: q.evse ? [q.evse] : [] }); return true; }
  if (remove && q) { removeQr(q); return true; }
  return false;
}
export function changeQr(el) {
  if (el.id === "qr-propose") { setOptions({ propose_scan: el.checked }); return true; }
  if (el.id === "qr-notify") { setOptions({ notify_arrival: el.checked }); return true; }
  if (el.id === "qr-radius") {
    const n = Math.round(Number(el.value));
    if (!(n >= 20 && n <= 300)) { toast(t("qr_radius_range")); el.value = ctx.state.ov?.charge_qr_options?.radius_m ?? 50; return true; }
    setOptions({ radius_m: n });
    return true;
  }
  return false;
}

/** A sheet of the map: start and pay there, or scan its QR. */
export const stationQr = (item) => ({
  pay: payButtons(item.qr),
  scan: canEdit() && !item.qr?.length && !item.own ? `<div class="btns"><button class="btn ghost" type="button" id="qr-scan-station">📷 ${esc(t("qr_scan_station"))}</button></div>` : "",
});
