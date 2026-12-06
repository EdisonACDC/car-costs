/* The QR codes of charging stations.
 *
 * When the car is parked at a station (or the phone is there, if its position was allowed), a banner
 * proposes to scan the station's QR: one tap opens the camera inside the app, the QR is read
 * (BarcodeDetector where there is one, else the bundled jsQR: iPhone; qrread.js) and kept on that station.
 * A photo from the gallery works too, and when nothing reads it the link can be pasted.
 * Afterwards "⚡ Start and pay" opens the saved link in the phone's browser: the operator's own page.
 * Car Costs never pays and never sees a card.
 *
 * Fake QR stickers are a known scam: only https links, the domain is always shown, and an unknown
 * domain, a link without the station's ID or another domain than the one saved are asked first
 * (Home Assistant decides, charge_qr.py). The links stay in Home Assistant. */

import * as auth from "./auth.js?v=__VERSION__";
import { LoginRequired } from "./auth.js?v=__VERSION__";
import { t, shortDate, num, symbol } from "./i18n.js?v=__VERSION__";
import { $, esc, buzz, toast, openSheet, confirmDialog, errorText } from "./ui.js?v=__VERSION__";
import { myPosition } from "./locate.js?v=__VERSION__";
import { decoder, loadPicture, readStill, Unreadable } from "./qrread.js?v=__VERSION__";
import { freshStation, showStation } from "./map.js?v=__VERSION__";
import { samePoint } from "./points.js?v=__VERSION__";
import { openInBrowser, payBrowser, setPayBrowser, mapsApp, setMapsApp, BROWSERS, MAPS, NAMES } from "./open.js?v=__VERSION__";

let ctx; // { state, refresh, relogin }
export function initQr(c) {
  ctx = c;
  document.addEventListener("click", paid);   // "Start and pay": which point (below)
  document.addEventListener("visibilitychange", cameBack);   // back at once: the page did not work?
}

const LATER_KEY = "car_costs_qr_later";   // "not now" for a station, until the next day
const ASK_EVERY = 55000;
let arrival = null, askedAt = 0, asking = null;

const store = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { /* blocked */ } return null; };
const today = () => new Date().toISOString().slice(0, 10);
const canEdit = () => ctx.state.perm === "edit";
export const stationLabel = (s) => s?.short || s?.name || s?.operator || t("qr_station");
/** "CS0002 · 01 CCS": the code on the sticker and the plug. */
export const pointLabel = (p, sep = " ") => [p?.short || t("pt_point"), p?.plug && p.plug !== "?" ? p.plug : ""].filter(Boolean).join(sep);
const plainId = (id) => String(id || "").toUpperCase().replace(/[*\- ]/g, "");
const sameId = (a, b) => !!a && !!b && (a === b || plainId(a) === plainId(b));
/** What the scanner needs of a station: also its points' IDs, so a QR finds its point. */
export const scanTarget = (item) => ({
  id: item.id, name: item.name, operator: item.operator, address: item.address, lat: item.lat, lon: item.lon,
  evse: [...new Set([...(item.evse || []), ...(item.points || []).map((p) => p.evse)].filter(Boolean))], points: item.points || [],
});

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
      if (arrival?.live?.length) livePoints(arrival.live);   // 0.5 rc 5: before "Start and pay"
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
  openScanner(scanTarget(found.station));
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
      if (e.target.closest("[data-scan]")) { buzz(8); openScanner(scanTarget(arrival.station)); }
      const pick = e.target.closest("[data-pick]");
      if (pick) { buzz(8); usedPoint(pick.dataset.pick, arrival.station).then(() => { arrival.ask_point = false; drawBanner(); }); }
    });
  }
  const a = arrival;
  const asking = !!a?.ask_point && canEdit() && askable(a.station).length > 1;
  const show = !!a && ctx.state.ov && !$("#ask") && !laterFor(a.station)
    && (asking || (a.propose_scan ? canEdit() : a.qr.length > 0 && ctx.state.tab === "overview"));
  el.hidden = !show;
  if (!show) { el.innerHTML = ""; return; }
  const name = stationLabel(a.station);
  const close = `<button type="button" class="arrival-x" data-later aria-label="${esc(t("qr_later"))}">✕</button>`;
  el.className = "arrival glass";
  el.innerHTML = asking
    ? `<div class="arrival-go" id="arrival-which"><b>${esc(t("pt_which_now", { station: name }))}</b><div class="pickbtns">${askable(a.station).map((p) => `<button type="button" class="btn ghost small" data-pick="${esc(p.evse)}">${esc(pointLabel(p))}</button>`).join("")}</div></div>${close}`
    : a.propose_scan
      ? `<button type="button" class="arrival-go" data-scan id="arrival-scan"><b>${esc(t("qr_arrival", { station: name }))}</b><span>📷 ${esc(t("qr_arrival_scan"))}</span></button>${close}`
      : `<div class="arrival-go"><b>${esc(t("qr_arrival_pay", { station: name }))}</b>${offerButtons(a)}</div>${close}`;
}

/** The points a QR of a whole pillar (or station) may have started: those it is for. */
const askable = (station) => (station?.points || []).filter((p) => p.evse && p.qr?.ask && p.fit !== false);

// ------------------------------------------------------------- start and pay
const https = (q) => /^https:\/\//i.test(q?.url || "");   // Home Assistant keeps only these
const pays = new Map();   // a button → { station, point: the point it starts, ask: the points to ask among }
let payCount = 0;

/** One "⚡ Start and pay": opens the operator's page; the point it was for is kept for the charge.
 * A pillar's (or station's) QR without a point: which one is asked afterwards. */
export function payLink(q, { station, point = null, ask = [], label = t("qr_start_pay"), small = false } = {}) {
  if (!https(q)) return "";
  if (pays.size > 400) pays.clear();
  const ref = `pay${++payCount}`;
  pays.set(ref, { station, point, ask: point ? [] : ask });
  return `<a class="btn pay ${small ? "small" : ""}" data-pay="${esc(q.id)}" data-pay-ref="${ref}" href="${esc(q.url)}" target="_blank" rel="noopener noreferrer">⚡ ${esc(label)}</a>`;
}
const domains = (codes) => `<div class="paydomain">🔒 ${esc([...new Set(codes.map((q) => q.domain))].join(" · "))}</div>`;

/** "⚡ Start and pay" for each QR saved at a station (where its points are not known). */
export function payButtons(codes, { small = false, station = null } = {}) {
  codes = (codes || []).filter(https);
  if (!codes.length) return "";
  const many = codes.length > 1;
  return `<div class="paybtns">${codes.map((q) => {
    const on = (station?.points || []).filter((p) => p.evse && (q.point ? sameId(p.evse, q.evse) : p.qr?.id === q.id));
    const label = `${t("qr_start_pay")}${many && (q.short || q.point) ? ` · ${q.short || q.point}` : ""}`;
    return payLink(q, { station, small, label, point: q.point ? q.evse : null, ask: q.point ? [] : on });
  }).join("")}${domains(codes)}</div>`;
}

/** At a station on arrival: the point I use and the free ones, each with its own button. */
export function offerButtons(a, { small = false } = {}) {
  const offered = (a.offer || []).map((id) => (a.station.points || []).find((p) => p.evse === id)).filter((p) => p?.qr);
  if (!offered.length) return payButtons(a.qr, { small, station: a.station });
  return `<div class="paybtns">${offered.map((p) => payLink(p.qr, { station: a.station, point: p.evse, small, label: pointLabel(p) })).join("")}${domains(offered.map((p) => p.qr))}</div>`;
}

/** A tap on "Start and pay": the page opens by itself (it is a link); here the point is kept. */
function paid(e) {
  const link = e.target.closest?.("a[data-pay-ref]");
  const how = link && pays.get(link.dataset.payRef);
  if (!how) return;
  // 0.5 rc 5: the car seems plugged in at another point of this pillar: asked first
  const other = suggestions.get(link.dataset.pay);
  if (other && how.point && Date.now() - other.at < SUGGEST_FOR && !samePoint(other.evse, how.point)) {
    e.preventDefault();
    buzz(8);
    carThere(other, { url: link.getAttribute("href"), qr: link.dataset.pay, how });
    return;
  }
  // 0.5 rc 4: in the browser chosen on this phone; the link stays the one saved from the QR
  if (openInBrowser(link.getAttribute("href"), { missing: browserMissing })) e.preventDefault();
  buzz(8);
  watchPay(link.dataset.pay, how);
  if (how.point) { usedPoint(how.point, how.station, { quiet: true }); return; }
  if (how.ask.length === 1) { usedPoint(how.ask[0].evse, how.station); return; }
  if (how.ask.length > 1 && canEdit()) setTimeout(() => askPoint(how.station, how.ask), 350);
}

// ------------------------------------------------- a page that does not work (0.5 rc 2)
const BACK_SOON = 10000;   // back in the app this soon after "Start and pay": the page did not open?
let lastPay = null;

/** After "Start and pay": Home Assistant asks the operator's page (a 404 cannot be seen from here),
 * and coming back at once is noticed. Either way: "Has the QR changed? 📷 Scan again". */
function watchPay(qrId, how, { asked = false } = {}) {
  if (!qrId) return;
  const pay = { qrId, station: how.station, point: how.point, at: Date.now(), left: document.hidden, said: false };
  lastPay = pay;
  const query = new URLSearchParams({ config_entry_id: ctx.state.entry, qr: qrId });
  auth.apiJson(`/api/car_costs/qr_check?${query}`).then((r) => {
    if (r?.gone) return brokenPage(pay, "gone");
    // 0.5 rc 5: only now known that the car is at another point: said at once, for coming back
    if (r?.suggest && !asked && how.point && !samePoint(r.suggest.evse, how.point)) {
      pay.said = true;
      carThere({ ...r.suggest, at: Date.now() }, { url: null, qr: qrId, how });
    }
  }).catch(() => {});
}

// ------------------------------------------------- the point the car is at (0.5 rc 5)
const suggestions = new Map();   // QR id → the point the car seems plugged in at
const SUGGEST_FOR = 10 * 60 * 1000;
const PLATFORM = /(^|\.)m8mit\.de$/i;

/** The QR codes of a station whose own page says more of their points (m8mit). */
export const liveIds = (item) => [...new Set([...(item.points || []).map((p) => p.qr), ...(item.qr || [])]
  .filter((q) => q && PLATFORM.test(q.domain || "")).map((q) => q.id))];

/** What the QR's own page says now of these QR codes' points (Home Assistant asks it at most
 * every 5 minutes); where the car seems plugged in is kept for "Start and pay". null: not asked. */
export async function livePoints(ids) {
  ids = [...new Set((ids || []).filter(Boolean))];
  if (!ids.length || !ctx?.state?.entry || ctx.state.ov?.charge_qr_options?.operator_data === false) return null;
  try {
    const query = new URLSearchParams({ config_entry_id: ctx.state.entry, qr: ids.join(",") });
    const answer = await auth.apiJson(`/api/car_costs/point_live?${query}`);
    for (const id of ids) {
      if (answer?.suggest?.[id]) suggestions.set(id, { ...answer.suggest[id], at: Date.now() });
      else suggestions.delete(id);
    }
    return answer;
  } catch (e) {
    if (e instanceof LoginRequired) ctx.relogin();
    return null;
  }
}

/** "Your car seems to be at CS0002 · 1 (CCS). Open that one?": that point's page, or this one's
 * anyway (`chosen.url` null: this one was opened already). Each a tap: the page opens from it. */
function carThere(other, chosen) {
  suggestions.delete(chosen.qr);
  const name = (p) => p?.short || t("pt_point");
  const label = `${name(other)}${other.plug ? ` (${other.plug})` : ""}`;
  const mine = (chosen.how.station?.points || []).find((p) => samePoint(p.evse, chosen.how.point));
  const sheet = openSheet(`<h2 id="pt-there-title">${esc(t("pt_car_there_title"))}</h2>
    <p class="note warn" id="pt-there-text">${esc(t("pt_car_there", { point: label }))}</p>
    <p class="muted">🔒 ${esc(other.domain || "")}</p>
    <div class="btns ${chosen.url ? "two" : ""}"><a class="btn" id="pt-there-yes" href="${esc(other.url)}" target="_blank" rel="noopener noreferrer">⚡ ${esc(t("pt_open_that", { point: name(other) }))}</a>
      ${chosen.url ? `<a class="btn ghost" id="pt-there-no" href="${esc(chosen.url)}" target="_blank" rel="noopener noreferrer">${esc(t("pt_open_this", { point: name(mine) || chosen.how.point }))}</a>` : `<button type="button" class="btn ghost" id="pt-there-no">${esc(t("close"))}</button>`}</div>`);
  sheet.el.id = "pt-there";
  const go = (e, url, point, qr) => {
    if (url && openInBrowser(url, { missing: browserMissing })) e.preventDefault();
    sheet.close();
    if (!url) return;
    watchPay(qr, { ...chosen.how, point }, { asked: true });
    usedPoint(point, chosen.how.station, { quiet: true });
  };
  $("#pt-there-yes", sheet.el).onclick = (e) => go(e, other.url, other.evse, other.qr);
  $("#pt-there-no", sheet.el).onclick = (e) => go(e, chosen.url, chosen.how.point, chosen.qr);
}
function cameBack() {
  const pay = lastPay;
  if (!pay || Date.now() - pay.at > BACK_SOON) return;
  if (document.hidden) { pay.left = true; return; }
  if (pay.left) brokenPage(pay, "back");
}
/** "Has the QR changed?": scan that point's QR again, or say the page works. */
function brokenPage(pay, why) {
  if (pay.said || !canEdit()) return;
  pay.said = true;
  if (lastPay === pay) lastPay = null;
  buzz([20, 40, 20]);
  const sheet = openSheet(`<h2 id="qr-broken-title">${esc(t("qr_broken_title"))}</h2>
    <p class="note warn" id="qr-broken-why">${esc(t(why === "gone" ? "qr_broken_gone" : "qr_broken_back"))}</p>
    <div class="btns two"><button class="btn" type="button" id="qr-broken-scan">📷 ${esc(t("qr_scan_again"))}</button>
      <button class="btn ghost" type="button" id="qr-broken-ok">${esc(t("qr_broken_ok"))}</button></div>`);
  sheet.el.id = "qr-broken";
  $("#qr-broken-scan", sheet.el).onclick = () => { sheet.close(); openScanner(scanTarget(pay.station || {})); };
  $("#qr-broken-ok", sheet.el).onclick = () => sheet.close();
}

/** The "⋯" of a point with "QR ✓" on the map: scan it again, or remove it. */
export function qrMenu(item, qrId, action, close = () => {}) {
  if (action === "again") { close(); openScanner(scanTarget(item)); return; }
  const q = (ctx.state.ov?.charge_qr || []).find((x) => x.id === qrId) || (item.points || []).map((p) => p.qr).find((x) => x?.id === qrId);
  if (q) removeQr(q, async () => { close(); document.dispatchEvent(new CustomEvent("cc-qr-saved")); showStation(await freshStation(item)); });
}

/** "Which point did you use?": the QR was the whole pillar's. */
export function askPoint(station, choices) {
  const sheet = openSheet(`<h2>${esc(t("pt_which"))}</h2><p class="muted">${esc(stationLabel(station))}</p>
    <div class="pickbtns big" id="pt-pick">${choices.map((p) => `<button type="button" class="btn ghost" data-pick="${esc(p.evse)}">${esc(pointLabel(p, " · "))}</button>`).join("")}</div>
    <div class="btns"><button type="button" class="btn ghost" id="pt-unknown">${esc(t("pt_dont_know"))}</button></div>`);
  sheet.el.id = "pt-ask";
  $("#pt-pick", sheet.el).onclick = (e) => {
    const b = e.target.closest("[data-pick]");
    if (!b) return;
    sheet.close();
    usedPoint(b.dataset.pick, station);
  };
  $("#pt-unknown", sheet.el).onclick = () => sheet.close();
}

/** The point used, kept in Home Assistant for the charge that follows. */
async function usedPoint(evse, station, { quiet = false } = {}) {
  if (!canEdit() || !evse) return;
  const point = (station?.points || []).find((p) => sameId(p.evse, evse));
  try {
    await auth.apiJson("/api/services/car_costs/set_charge_point?return_response", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config_entry_id: ctx.state.entry, evse, station_id: station?.id != null ? String(station.id) : null, latitude: station?.lat ?? null, longitude: station?.lon ?? null }),
    });
  } catch (e) {
    if (e instanceof LoginRequired) return ctx.relogin();
    if (!quiet) toast(t("save_error", { msg: errorText(e.message) }));
    return;
  }
  if (!quiet) toast(t("pt_saved", { point: point ? pointLabel(point, " · ") : evse }));
  askedAt = 0;
}

// ------------------------------------------------------------------ camera
let reading = null;   // the scanner that is open: { stop }

const DEEP_AFTER = 5000;   // the camera found nothing for so long: try bigger and closer too

/** What happened when a QR was looked for, in Home Assistant's log (never the picture). */
function report(result, more = {}) {
  auth.apiJson("/api/services/car_costs/report_qr_read", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ config_entry_id: ctx.state.entry, result, ...more }),
  }).catch(() => { /* only a note */ });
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
    <div class="btns" id="qr-paste-wrap" hidden><button class="btn ghost" type="button" id="qr-paste">📋 ${esc(t("qr_paste"))}</button></div>
    <form id="qr-paste-form" class="pasteform" hidden><div class="field"><label for="qr-link">${esc(t("qr_paste_label"))}</label>
      <input id="qr-link" type="url" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="https://…"></div>
      <div class="btns"><button class="btn" type="submit">${esc(t("qr_paste_save"))}</button></div></form>
    <p class="footnote">${esc(t("qr_private"))}</p>`, { onClose: () => { stop(); if (reading?.sheet === sheet) reading = null; } });
  const video = $("#qr-video", sheet.el), hint = $("#qr-hint", sheet.el), canvas = document.createElement("canvas");
  let stream = null, timer = null, done = false, busy = false, read = null, torch = false, refused = "", since = 0, deepAt = 0;
  const big = document.createElement("canvas");
  const offerPaste = () => { $("#qr-paste-wrap", sheet.el).hidden = !$("#qr-paste-form", sheet.el).hidden; };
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
    if (!navigator.mediaDevices?.getUserMedia) { say(t(window.isSecureContext ? "qr_no_camera" : "qr_need_https"), true); offerPaste(); return; }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false });
    } catch (e) {
      // iPhone opens the camera only after a tap: one more, here
      $("#qr-start-wrap", sheet.el).hidden = false;
      say(t(e?.name === "NotAllowedError" ? "qr_camera_tap" : "qr_no_camera"), e?.name !== "NotAllowedError");
      if (e?.name !== "NotAllowedError") offerPaste();
      return;
    }
    if (!reading || reading.sheet !== sheet) return stop();
    $("#qr-start-wrap", sheet.el).hidden = true;
    video.srcObject = stream;
    await video.play().catch(() => {});
    const track = stream.getVideoTracks()[0];
    try { $("#qr-torch", sheet.el).hidden = !track?.getCapabilities?.().torch; } catch { /* not told */ }
    try { read ||= await decoder(); } catch { say(t("qr_no_decoder"), true); offerPaste(); return; }
    since = Date.now(); deepAt = 0;
    timer = setInterval(async () => {
      if (busy || done || !video.videoWidth) return;
      busy = true;
      try {
        let text = await read(frame(canvas, video, video.videoWidth, video.videoHeight));
        // nothing for 5 s: now and then the whole frame, bigger and in parts (a small or far sticker)
        if (!text && Date.now() - since > DEEP_AFTER && Date.now() - deepAt > 1500) {
          const deep = await readStill(video, video.videoWidth, video.videoHeight, read, { budget: 1500, from: 1600, canvas: big, stop: () => done || !timer });
          deepAt = Date.now();
          text = deep.text;
          if (text) report("read", { source: "camera", tries: deep.tries, ms: Math.round(deep.ms), width: video.videoWidth, height: video.videoHeight });
        }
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
    if (!file || busy) return;
    const facts = { source: "photo", type: file.type || file.name.split(".").pop() || "", size_kb: Math.round(file.size / 1024) };
    const label = $("#qr-photo", sheet.el);
    busy = true;
    label.classList.add("busy");
    say(t("qr_searching"));
    let picture = null;
    try {
      picture = await loadPicture(file);
      read ||= await decoder();
      const got = await readStill(picture.source, picture.width, picture.height, read, { canvas: big });
      const more = { ...facts, width: picture.width, height: picture.height, tries: got.tries, ms: Math.round(got.ms) };
      if (got.text) {
        report("read", more);
        busy = false;
        label.classList.remove("busy");
        return found(got.text);
      }
      report("no_qr", { ...more, time_up: got.timeUp });
      say(t("qr_not_found"), true);
    } catch (err) {
      const unreadable = err instanceof Unreadable;
      report(unreadable ? "unreadable" : "no_decoder", { ...facts, error: String(err?.cause?.message || err?.message || err).slice(0, 120) });
      say(t(unreadable ? "qr_unreadable" : "qr_no_decoder"), true);
    } finally {
      picture?.close();
      busy = false;
      label.classList.remove("busy");
    }
    offerPaste();
  };
  $("#qr-paste", sheet.el).onclick = () => {
    $("#qr-paste-wrap", sheet.el).hidden = true;
    $("#qr-paste-form", sheet.el).hidden = false;
    $("#qr-link", sheet.el).focus();
  };
  $("#qr-paste-form", sheet.el).onsubmit = async (e) => {
    e.preventDefault();
    const text = $("#qr-link", sheet.el).value.trim();
    if (!text || done) return;
    done = true;
    stop();
    const kept = await keep(station, text, sheet);
    if (!kept) done = false;
  };
  startCamera();
}

// ------------------------------------------------------------------ keeping it
async function save(station, url, confirm) {
  const body = {
    config_entry_id: ctx.state.entry, url, confirm,
    station_id: String(station.id), station_name: station.name || null, operator: station.operator || null, address: station.address || null,
    latitude: station.lat ?? null, longitude: station.lon ?? null, evse: scanTarget(station).evse.slice(0, 40),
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
  savedScreen(station, answer.qr, !!answer.already, !!answer.replaced);
  if (answer.already) return true;
  document.dispatchEvent(new CustomEvent("cc-qr-saved"));
  arrival = null; askedAt = 0;
  await ctx.refresh({ quiet: true });
  lookArrival({ force: true });
  return true;
}

/** "✓ QR saved – Station · CS0002 · 1 · CCS 50 kW": stays until OK, then the station's sheet with
 * that point lit up. The same QR again: "This QR was already saved (CS0002 · 1, since 05/12)". */
function savedScreen(station, q, already, replaced = false) {
  buzz(already ? [20] : [30, 60, 30]);
  const name = stationLabel(station);
  const code = q.short || (q.point ? t("qr_point", { n: q.point }) : "");
  const plugOf = (p) => [p?.plug && p.plug !== "?" && p.plug_sure !== false ? p.plug : "", p?.kw ? `${p.kw} kW` : "", p?.price_by === "operator" ? `${num(p.price, 2)} ${symbol()}/kWh` : ""].filter(Boolean).join(" ");
  const where = (p) => [name, code, plugOf(p)].filter(Boolean).join(" · ");
  const known = (station.points || []).find((p) => samePoint(p.evse, q.evse));
  const sheet = openSheet(`<div class="qrdone ${already ? "again" : ""}" id="qr-done">
      <div class="tick" aria-hidden="true">${already ? "ℹ️" : "✓"}</div>
      <h2 id="qr-done-title">${esc(already ? t("qr_already_title") : replaced ? t("qr_updated", { point: code || name }) : t("qr_done_title"))}</h2>
      <p class="where" id="qr-done-where">${esc(where(known))}</p>
      ${already ? `<p class="muted" id="qr-done-already">${esc(t("qr_already", { point: code || name, date: fmtDay(q.saved) }))}</p>` : ""}
      <p class="muted">🔒 ${esc(q.domain)}</p>
      <div class="btns two">${payLink(q, { station, point: q.point ? q.evse : null, label: t("qr_pay_now") })}<button type="button" class="btn ghost" id="qr-done-ok">${esc(t("qr_done_ok"))}</button></div></div>`);
  sheet.el.id = "qr-saved";
  const fresh = freshStation(station);
  let chosen = null, asked = null;
  fresh.then((item) => {
    const point = (item?.points || []).find((p) => samePoint(p.evse, q.evse));
    const line = $("#qr-done-where", sheet.el);
    if (point && line) line.textContent = where(point);
    // 0.5 rc 4: the plug is not known for certain: asked once, the likely one chosen already
    if (!point || point.plug_sure !== false || !q.point || !canEdit() || already) return;
    asked = point;
    chosen = ["CCS", "Type 2"].includes(point.plug_guess) ? point.plug_guess : null;
    const pick = (plug, label) => `<button type="button" class="btn ghost ${chosen === plug ? "on" : ""}" data-plug="${esc(plug)}" aria-pressed="${chosen === plug}">${esc(label)}</button>`;
    $("#qr-done-where", sheet.el).insertAdjacentHTML("afterend", `<div class="plugask" id="qr-plug"><b>${esc(t("plug_ask"))}</b>
      <div class="pickbtns">${pick("CCS", `⚡ ${t("plug_ccs")}`)}${pick("Type 2", `🔌 ${t("plug_type2")}`)}</div></div>`);
    $("#qr-plug", sheet.el).onclick = (ev) => {
      const b = ev.target.closest("[data-plug]");
      if (!b) return;
      chosen = b.dataset.plug;
      sheet.el.querySelectorAll("#qr-plug [data-plug]").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", String(x === b)); });
      buzz(5);
    };
  });
  $("#qr-done-ok", sheet.el).onclick = async () => {
    sheet.close();
    if (asked && chosen) {
      await setPlug(asked.evse, chosen);
      showStation(await freshStation(station), q.evse);
      return;
    }
    showStation(await fresh, q.evse);
  };
}

function checkText(answer) {
  const c = answer.check;
  const lines = [t("qr_domain_is", { domain: c.domain })];
  if (answer.old_domain) lines.push(t("qr_other_domain", { old: answer.old_domain, domain: c.domain }));
  if (c.warn.length) lines.push(t("qr_sticker"));
  for (const w of c.warn) lines.push(t(`qr_warn_${w}`));
  return lines.join("\n\n");
}

/** The browser chosen did not open (0.5 rc 4): said once, the normal link a tap away. */
async function browserMissing(name, url) {
  const yes = await confirmDialog({ title: t("open_missing_title", { app: name }), text: t("open_missing", { app: name }), ok: t("open_normal_link"), no: t("close"), danger: false });
  if (yes) window.open(url, "_blank", "noopener");
}

/** The plug of a point, as the user says (0.5 rc 4). `seen`: the charge that was asked about. */
export async function setPlug(evse, plug, seen = null) {
  try {
    await auth.apiJson("/api/services/car_costs/set_point_plug?return_response", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config_entry_id: ctx.state.entry, evse, plug, ...(seen ? { seen } : {}) }),
    });
  } catch (e) {
    if (e instanceof LoginRequired) { ctx.relogin(); return false; }
    toast(t("save_error", { msg: errorText(e.message) }));
    return false;
  }
  toast(t("plug_saved", { plug: plugName(plug) }));
  return true;
}
export const plugName = (plug) => (plug === "CCS" ? t("plug_ccs") : plug === "Type 2" ? t("plug_type2") : plug === "CHAdeMO" ? "CHAdeMO (DC)" : plug);

// ------------------------------------------------------------------ settings
const fmtDay = (iso) => { try { return shortDate(iso.slice(0, 10)); } catch { return iso.slice(0, 10); } };

/** Settings: the options and the QR codes saved, with Remove / Scan again. */
export function qrBox() {
  const ov = ctx.state.ov;
  const codes = ov.charge_qr || [];
  const o = ov.charge_qr_options || { propose_scan: true, notify_arrival: true, radius_m: 50 };
  const edit = canEdit();
  const sw = (id, on, label) => `<div class="row"><label class="k" for="${id}">${esc(label)}</label><label class="switch"><input type="checkbox" id="${id}" ${on ? "checked" : ""} ${edit ? "" : "disabled"}></label></div>`;
  // 0.5 rc 4: kept on this phone, so also for who only looks
  const choice = (id, label, list, now, name) => `<div class="row"><label class="k" for="${id}">${esc(label)}</label><select id="${id}">${list.map((v) => `<option value="${v}" ${v === now ? "selected" : ""}>${esc(name(v))}</option>`).join("")}</select></div>`;
  const row = (q) => `<div class="qrrow" data-qr="${esc(q.id)}"><div class="m"><span class="t">${esc(q.name || q.operator || t("qr_station"))}${q.short ? ` · ${esc(q.short)}` : q.point ? ` · ${esc(t("qr_point", { n: q.point }))}` : ""}</span>
      <span class="d">🔒 ${esc(q.domain)}${q.warned ? " · ⚠️" : ""} · ${esc(t("qr_saved_on", { date: fmtDay(q.saved) }))}</span></div>
      ${edit ? `<div class="btns two"><button class="btn ghost small" type="button" data-qr-again="${esc(q.id)}">📷 ${esc(t("qr_scan_again"))}</button><button class="btn danger small" type="button" data-qr-remove="${esc(q.id)}">${esc(t("qr_remove"))}</button></div>` : ""}</div>`;
  return `<section class="group glass" id="qrbox"><h3>${esc(t("qr_title"))}</h3>
    ${sw("qr-propose", o.propose_scan, t("qr_opt_propose"))}
    ${sw("qr-notify", o.notify_arrival, t("qr_opt_notify"))}
    ${sw("qr-operator", o.operator_data !== false, t("qr_opt_operator"))}
    <div class="footnote">${esc(t("qr_opt_operator_note"))}</div>
    <div class="row"><span class="k">${esc(t("qr_opt_radius"))}</span><input id="qr-radius" type="number" inputmode="numeric" min="20" max="300" step="5" value="${esc(o.radius_m)}" ${edit ? "" : "disabled"}></div>
    ${choice("pay-browser", t("open_pay_with"), BROWSERS, payBrowser(), (b) => (b === "default" ? t("open_default_browser") : NAMES[b]))}
    ${choice("maps-app", t("open_maps_with"), MAPS, mapsApp(), (m) => (m === "default" ? t("open_default_maps") : NAMES[m]))}
    <div class="footnote">${esc(t("open_phone_note"))}</div>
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

async function removeQr(q, after = null) {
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
  if (after) await after();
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
  if (el.id === "qr-operator") { setOptions({ operator_data: el.checked }); return true; }
  if (el.id === "pay-browser") { setPayBrowser(el.value); buzz(5); toast(t("open_saved")); return true; }
  if (el.id === "maps-app") { setMapsApp(el.value); buzz(5); toast(t("open_saved")); return true; }
  if (el.id === "qr-radius") {
    const n = Math.round(Number(el.value));
    if (!(n >= 20 && n <= 300)) { toast(t("qr_radius_range")); el.value = ctx.state.ov?.charge_qr_options?.radius_m ?? 50; return true; }
    setOptions({ radius_m: n });
    return true;
  }
  return false;
}

/** A sheet of the map: start and pay there, or scan its QR (with its points: at each point). */
export const stationQr = (item) => (item.points?.length ? { pay: "", scan: "" } : {
  pay: payButtons(item.qr, { station: item }),
  scan: canEdit() && !item.qr?.length && !item.own ? `<div class="btns"><button class="btn ghost" type="button" id="qr-scan-station">📷 ${esc(t("qr_scan_station"))}</button></div>` : "",
});
