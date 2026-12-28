/* "＋" sheet, receipt scan flow, entry forms and entry details. */

import { api, apiJson, ApiError, LoginRequired } from "./auth.js?v=__VERSION__";
import { t, num, eur, dateLabel, todayIso, symbol, clockLabel, relativeDay, isoDay } from "./i18n.js?v=__VERSION__";
import { $, $$, esc, buzz, toast, openSheet, sheetHead, closeAllSheets, errorText, confirmDialog, receiptUrl, forgetReceipt, viewImage, shrinkImage, parseNum } from "./ui.js?v=__VERSION__";
import { myPosition } from "./locate.js?v=__VERSION__";
import { cardFields, cardAuto, cardPreview, cardData, cardRows, CARD_KEYS } from "./cards.js?v=__VERSION__";

let ctx; // { state, refresh, relogin, putOnMap, savePlace }
export function initForms(c) { ctx = c; }

const service = (name, data) => apiJson(`/api/services/car_costs/${name}`, {
  method: "POST", headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ config_entry_id: ctx.state.entry, ...data }),
});

function setSheet(sheet, html) { sheet.el.innerHTML = `${sheetHead()}${html}`; sheet.el.scrollTop = 0; }

// ------------------------------------------------------------------- ＋ sheet
export function openAdd() {
  buzz();
  const waiting = ctx.state.ov.pending_receipts?.at(-1);   // a photo that could not be read yet
  const sheet = openSheet(`<h2>${esc(t("add_title"))}</h2>
    ${waiting ? `<button class="choice waiting" data-pending><span class="e">🧾</span><span><b>${esc(t("pending_title"))}</b><small>${esc(t("pending_sub", { time: when(waiting.at) }))}</small></span></button>` : ""}
    <label class="choice primary" for="scanfile"><span class="e">📷</span><span><b>${esc(t("add_scan"))}</b><small>${esc(t("add_scan_sub"))}</small></span>
      <input id="scanfile" class="vh" type="file" accept="image/*" aria-label="${esc(t("add_scan"))}"></label>
    <label class="choice primary pdf" for="scanpdf" id="add-pdf"><span class="e">📄</span><span><b>${esc(t("add_pdf"))}</b><small>${esc(t("add_pdf_sub"))}</small></span>
      <input id="scanpdf" class="vh" type="file" accept="application/pdf" aria-label="${esc(t("add_pdf"))}"></label>
    <p class="muted pdfhelp" id="pdfhelp">${esc(t("pdf_help"))}${/android/i.test(navigator.userAgent) ? `<br>${esc(t("pdf_help_android"))}` : ""}</p>
    <button class="choice" data-kind="refuel"><span class="e">⛽</span><span><b>${esc(t("add_refuel"))}</b><small>${esc(t("add_refuel_sub"))}</small></span></button>
    <button class="choice" data-kind="charge"><span class="e">🔌</span><span><b>${esc(t("add_charge"))}</b><small>${esc(t("add_charge_sub"))}</small></span></button>`);
  for (const id of ["#scanfile", "#scanpdf"]) $(id, sheet.el).onchange = (e) => { const file = e.target.files[0]; if (file) scanFlow(sheet, { file }); };
  sheet.el.onclick = (e) => {
    if (e.target.closest("[data-pending]")) return scanFailed(sheet, { message: t("pending_text"), title: t("pending_title"), image: waiting.image });
    const b = e.target.closest("[data-kind]");
    if (b) openForm(sheet, { mode: "add", kind: b.dataset.kind });
  };
}

/** A form already filled with a place of the map: station, price and position. */
export function openAt(spot) {
  openForm(openSheet(""), {
    mode: "add", kind: spot.kind, location: "public", unitPrice: spot.price || 0,
    place: spot.lat != null ? { latitude: spot.lat, longitude: spot.lon } : null,
    values: { station: spot.station, note: spot.note || "" },
    operator: spot.operator || "", ac: spot.ac, dc: spot.dc,
  });
}

// ------------------------------------------------------------------- receipt
const retryWaits = () => globalThis.CC_RETRY_WAITS || [2000, 5000, 12000];
const when = (iso) => {
  const day = isoDay(new Date(iso));
  return day === todayIso() ? clockLabel(iso) : `${relativeDay(day)} ${clockLabel(iso)}`;
};
const receiptPath = (query) => `/api/car_costs/receipt/${ctx.state.entry}?${query}`;
const again = (image) => `again=${encodeURIComponent(image)}&once=1`;

async function post(query, body) {
  const res = await api(receiptPath(query), { method: "POST", body });
  return { res, body: await res.json().catch(() => ({})) };
}

const isPdf = (file) => file.type === "application/pdf" || /\.pdf$/i.test(file.name || "");

async function photoForm(file) {
  const fd = new FormData();
  if (isPdf(file)) fd.append("file", file, "receipt.pdf");
  else fd.append("file", await shrinkImage(file), "receipt.jpg");
  return fd;
}

/** Have a photo read: `from` is {file}, or {image} for one that already waits on the server.
 * While the service is busy it is asked again after 2, 5 and 12 seconds, with the same photo.
 * `busy(text, image)` says so; null is returned when nobody is waiting for the answer any more. */
async function readPhoto(from, busy, alive = () => true) {
  let answer = from.image ? await post(again(from.image)) : await post("once=1", await photoForm(from.file));
  const waits = retryWaits();
  for (let n = 0; n < waits.length; n++) {
    const { res, body } = answer;
    if (!(res.status === 422 && body.retry && body.image)) break;
    busy(t("scan_busy", { name: body.provider || t("ai_service"), n: n + 1, of: waits.length }), body.image);
    await new Promise((done) => setTimeout(done, waits[n]));
    if (!alive()) return null;
    answer = await post(again(body.image));
  }
  return answer;
}

/** Send a photo to <media>/car_costs; with `read` the AI also reads it. */
async function uploadPhoto(file, read) {
  const { res, body } = read ? await readPhoto({ file }, (message) => toast(message)) : await post("read=0", await photoForm(file));
  if (res.status === 422 && body.image) return { image: body.image, result: null, why: body.error || "" };   // saved, not read
  if (!res.ok) throw new ApiError(body.message || body.error || `HTTP ${res.status}`, res.status, body);
  return { image: body.image || body.result.image, result: body.result || null, why: "" };
}

function photoFailed(e) {
  if (e instanceof LoginRequired) return ctx.relogin();
  toast(t("photo_failed", { msg: errorText(e.message) }));
}

async function scanFlow(sheet, from) {
  const pdf = !!from.file && isPdf(from.file);
  const preview = from.file && !pdf ? URL.createObjectURL(from.file) : "";
  setSheet(sheet, `<div class="scanning"><div class="scanbox ${pdf ? "pdf" : ""}" ${preview ? `style="background-image:url('${preview}')"` : ""}>${pdf ? "📄" : ""}</div>
    <b id="scantext" aria-live="polite">${esc(t("scanning"))}</b></div>`);
  buzz(12);
  let image = from.image || null;
  const box = $("#scantext", sheet.el);
  try {
    const answer = await readPhoto(from, (message, saved) => { image = saved; box.textContent = message; }, () => box.isConnected);
    if (!answer || !box.isConnected) return ctx.refresh();   // closed meanwhile: the photo waits
    const { res, body } = answer;
    if (res.status === 422) {
      scanFailed(sheet, { message: body.error || "", image: body.image || image, noAi: body.code === "no_ai" });
      return ctx.refresh();
    }
    if (body.code === "photo_gone") { toast(body.message); sheet.close(); return ctx.refresh(); }
    if (!res.ok) throw new ApiError(body.message || `HTTP ${res.status}`, res.status, body);
    const r = body.result;
    if (r.duplicate) { buzz([20, 30, 20]); return alreadyKnown(sheet, r.duplicate); }
    const read = new Set(), missing = new Set();
    (r[r.kind === "refuel" ? "liters" : "kwh"] ? read : missing).add("qty");
    (r.total_cost != null ? read : missing).add("total");
    if (r.station) read.add("station");
    buzz([10, 40, 10]);
    openForm(sheet, {
      mode: "add", kind: r.kind, scan: true, allowKind: true, image: r.image, read, missing, session: sessionOf(r),
      location: "public",
      values: { date: r.date, station: r.station || "", qty: r.liters ?? r.kwh ?? "", total: r.total_cost ?? "", note: r.fuel || "" },
    });
  } catch (e) {
    if (e instanceof LoginRequired) return ctx.relogin();
    if (box.isConnected) scanFailed(sheet, { message: errorText(e.message || ""), image, file: from.file });
  } finally {
    if (preview) setTimeout(() => URL.revokeObjectURL(preview), 60000);
  }
}

/** "This receipt is already registered": the entry it is, never a second one. */
function alreadyKnown(sheet, dup) {
  const entry = ctx.state.ov.entries.find((x) => x.id === dup.id);
  const what = [dup.date && dateLabel(dup.date), dup.time_start, dup.station].filter(Boolean).join(" · ");
  setSheet(sheet, `<h2 id="dup-title">${esc(t("dup_title"))}</h2>
    <div class="note warn" id="dupnote">🧾 ${esc(what)}</div>
    <div class="btns ${entry ? "two" : ""}">${entry ? `<button class="btn" id="dup-open">${esc(t("dup_open"))}</button>` : ""}
      <button class="btn ${entry ? "ghost" : ""}" id="dup-close">${esc(t("dup_close"))}</button></div>`);
  if (entry) $("#dup-open", sheet.el).onclick = () => { sheet.close(); openDetail({ entry }); };
  $("#dup-close", sheet.el).onclick = () => sheet.close();
}

/** A receipt shared to the app from the mail app (Android: Share → Car Costs). The service
 * worker keeps the file just long enough for this page to read it. */
export async function openShared() {
  const url = new URL(location.href);
  url.searchParams.delete("share");
  history.replaceState(null, "", url);
  let file = null;
  try {
    const cache = await caches.open("car-costs-share");
    const res = await cache.match("shared-receipt");
    if (res) {
      const blob = await res.blob();
      const name = decodeURIComponent(res.headers.get("X-Name") || "receipt");
      file = new File([blob], name, { type: blob.type || (/\.pdf$/i.test(name) ? "application/pdf" : "") });
    }
    await cache.delete("shared-receipt");
  } catch { /* no cache here: nothing was shared */ }
  if (!file) return toast(t("share_none"));
  scanFlow(openSheet(""), { file });
}

/** The photo could not be read: try the same one again, type it in, or throw it away. */
function scanFailed(sheet, { message, title = "", image = null, file = null, noAi = false }) {
  const retry = !noAi && !!(image || file);
  setSheet(sheet, `<h2>${esc(title || (noAi ? t("no_ai_title") : t("ai_failed")))}</h2>
    <div class="note warn" id="scanwhy">${esc(noAi ? t("no_ai_text") : message)}</div>
    <div class="btns ${retry ? "two" : ""}">${retry ? `<button class="btn" id="again">↻ ${esc(t("retry"))}</button>` : ""}
      <button class="btn ${retry ? "ghost" : ""}" id="manual">${esc(t("enter_manual"))}</button></div>
    ${image ? `<p class="muted photokept">${esc(t("photo_kept"))}</p><div class="btns"><button class="btn ghost" id="discard">🗑️ ${esc(t("photo_discard"))}</button></div>` : ""}`);
  if (retry) $("#again", sheet.el).onclick = () => scanFlow(sheet, image ? { image } : { file });
  $("#manual", sheet.el).onclick = () => openForm(sheet, { mode: "add", kind: "refuel", image, allowKind: true });
  if (image) $("#discard", sheet.el).onclick = async () => {
    try { await post(`discard=${encodeURIComponent(image)}`); }
    catch (e) { return photoFailed(e); }
    sheet.close();
    toast(t("photo_discarded"));
    await ctx.refresh();
  };
}

// ----------------------------------------------------------------- the form
function lastStation(kind) {
  const entries = ctx.state.ov.entries;
  if (kind === "refuel") return ctx.state.ov.last_station || "";
  return entries.find((e) => e.kind === "charge" && e.location !== "home" && e.station)?.station || "";
}
function stationList() {
  return [...new Set(ctx.state.ov.entries.map((e) => e.station).filter(Boolean))].slice(0, 12);
}

function field({ id, label, value = "", type = "text", cls = "", hint = "", list = "", mode = "" }) {
  return `<div class="field ${cls}" data-f="${id}"><label for="f_${id}">${esc(label)}</label>
    <input id="f_${id}" name="${id}" type="${type}" value="${esc(value)}" ${mode ? `inputmode="${mode}"` : ""} ${list ? `list="${list}"` : ""}
      autocomplete="off" autocapitalize="${type === "text" && !mode ? "words" : "off"}" enterkeyhint="done">
    ${hint ? `<div class="hint">${esc(hint)}</div>` : ""}</div>`;
}

/** Price per kWh of a charge saved without an amount (0 = an amount is needed). */
const emptyPrice = (home) => (home ? ctx.state.ov.electricity_price : ctx.state.ov.away_price || 0);

/** The price per kWh that a total and a quantity make ("" without both). */
const unitOf = (v) => {
  const q = parseNum(v.qty), c = parseNum(v.total);
  return q > 0 && c >= 0 ? String(Math.round((c / q) * 1000) / 1000) : "";
};
/** The total that a price per kWh makes; a price is never saved as the total. */
const totalOf = (qty, unit) => {
  const q = parseNum(qty), u = parseNum(unit);
  return q > 0 && u >= 0 ? (Math.round(q * u * 100) / 100).toFixed(2) : "";
};
/** Under this average per kWh a total is most likely a price typed in its place. */
const LOW_PER_KWH = 0.1;
/** A small figure in the total's field that is most likely the price per kWh: it makes next to
 * nothing per kWh, or it is exactly the home price. */
const isPrice = (qty, total, homePrice) =>
  qty > 1.5 && total > 0 && total <= 2 && (total / qty < LOW_PER_KWH || Math.abs(total - homePrice) < 0.0005);

/** The icons a charge can be marked with (the same keys as the integration's). */
export const CHARGE_ICONS = { mum: "👩", friends: "👥", family: "👵", work: "💼", holiday: "🏖️", house: "🏡", star: "⭐" };

const iconPicker = (chosen) => `<div class="field" data-f="icon"><label>${esc(t("f_icon"))}</label><div class="chips iconpick">${["", ...Object.keys(CHARGE_ICONS)]
  .map((k) => `<button type="button" class="chip ${(chosen || "") === k ? "on" : ""}" data-icon="${k}" aria-pressed="${(chosen || "") === k}" aria-label="${esc(t(k ? `icon_${k}` : "icon_none"))}">${k ? CHARGE_ICONS[k] : esc(t("icon_none"))}</button>`).join("")}</div></div>`;

function formHtml(f) {
  const refuel = f.kind === "refuel";
  const home = !refuel && f.location === "home";
  const v = f.values;
  if (!refuel && !f.unitTyped) v.unit = unitOf(v);
  const flag = (k) => (f.read.has(k) ? "read" : f.missing.has(k) ? "missing" : "");
  const title = f.mode === "edit" ? t("edit") : f.scan ? t("scan_check") : refuel ? t("add_refuel") : t("add_charge");
  const price = refuel ? 0 : emptyPrice(home);
  const card = !refuel && !home && !!v.card;
  const optional = home || price > 0 || card;
  return `<h2>${esc(title)}</h2>
  ${f.scan ? `<p class="muted" style="margin:-6px 2px 12px">${esc(f.missing.size ? t("scan_missing") : "✓ " + t("scan_hint_read"))}</p>` : ""}
  ${f.session?.receipt_read === "pdf" ? `<div class="note pdfread" id="f_pdfread">📄 ${esc(t("pdf_read_note"))}${f.session.receipt_no ? `<br>${esc(t("f_receipt_no"))}: <b id="f_receiptno">${esc(f.session.receipt_no)}</b>` : ""}</div>` : ""}
  <form class="form" novalidate>
    ${f.allowKind ? `<div class="seg" data-seg="kind"><button type="button" data-v="refuel" class="${refuel ? "on" : ""}">⛽ ${esc(t("add_refuel"))}</button><button type="button" data-v="charge" class="${refuel ? "" : "on"}">🔌 ${esc(t("add_charge"))}</button></div>` : ""}
    ${refuel ? "" : `<div class="seg" data-seg="location"><button type="button" data-v="home" class="${home ? "on" : ""}">🏠 ${esc(t("place_home"))}</button><button type="button" data-v="public" class="${home ? "" : "on"}">🔌 ${esc(t("place_public"))}</button></div>`}
    ${refuel ? "" : iconPicker(v.icon)}
    <div class="two">
      ${field({ id: "date", label: t("f_date"), value: v.date, type: "date" })}
      ${field({ id: "qty", label: refuel ? t("f_liters") : t("f_kwh"), value: v.qty, mode: "decimal", cls: flag("qty") })}
    </div>
    ${refuel ? `<div class="two">
      ${field({ id: "total", label: optional ? t("f_total_opt") : t("f_total"), value: v.total, mode: "decimal", cls: flag("total"), hint: card ? t("card_total_hint") : optional ? t(home ? "home_cost_hint" : "away_cost_hint", { price: num(price, 3) }) : "" })}
      ${field({ id: "km", label: t("f_km"), value: v.km ?? "", mode: "numeric" })}
    </div>` : `<div class="two">
      ${field({ id: "total", label: optional ? t("f_total_opt") : t("f_total"), value: v.total, mode: "decimal", cls: flag("total"), hint: card ? t("card_total_hint") : optional ? t(home ? "home_cost_hint" : "away_cost_hint", { price: num(price, 3) }) : "" })}
      ${field({ id: "unit", label: t("f_unit"), value: v.unit ?? "", mode: "decimal" })}
    </div>
    <div id="asPrice"></div>
    ${field({ id: "km", label: t("f_km"), value: v.km ?? "", mode: "numeric" })}`}
    ${home ? "" : field({ id: "station", label: t("f_station"), value: v.station, list: "stations", cls: flag("station") })}
    ${refuel || home ? "" : cardFields(ctx.state.ov, f)}
    ${refuel && ctx.state.ov.vehicle_type !== "electric" ? field({ id: "level", label: t("f_level"), value: v.level ?? "", mode: "decimal", hint: t("f_level_hint") }) : ""}
    ${f.unitPrice > 0 && !home ? `<div class="muted herePrice">${esc(t("price_here", { price: `${num(f.unitPrice, 3)} ${symbol()}/${refuel ? "L" : "kWh"}` }))}</div>` : ""}
    <datalist id="stations">${stationList().map((s) => `<option value="${esc(s)}">`).join("")}</datalist>
    ${f.mode === "add" && !f.scan ? `<label class="btn ghost photo" id="photo">${f.photoBusy ? `<span class="spin small"></span>${esc(t("photo_reading"))}` : f.image ? `✓ ${esc(t("photo_attached"))} · ${esc(t("photo_change"))}` : `📷 ${esc(t("photo_receipt"))}`}
      <input class="vh" id="f_photo" type="file" accept="image/*,application/pdf" aria-label="${esc(t("photo_receipt"))}"></label>` : ""}
    <div class="muted" id="priceLine" style="min-height:20px;text-align:center"></div>
    <div class="btns"><button class="btn" type="submit" id="save">${esc(t("save"))}</button></div>
  </form>`;
}

function collect(sheet, f) {
  for (const k of ["date", "qty", "total", "unit", "km", "station", "level", ...CARD_KEYS]) {
    const el = $(`#f_${k}`, sheet.el);
    if (el) f.values[k] = el.value;
  }
}

const SESSION_KEYS = ["time_start", "time_end", "evse_id", "receipt_no", "receipt_read"];
const minutes = (hhmm) => { const [h, m] = String(hhmm).split(":").map(Number); return h * 60 + m; };

/** A charge already entered (by hand or from another receipt) at the same time of the same day,
 * that a receipt completes instead of adding a second one: started within 10 minutes, or,
 * without a time, of about the same kWh. */
function sameCharge(date, session, kwh) {
  return ctx.state.ov.entries.find((e) => e.kind === "charge" && !e.confirm && e.source !== "auto" && e.date === date && e.location !== "home"
    && (e.time_start && session?.time_start ? Math.abs(minutes(e.time_start) - minutes(session.time_start)) <= 10
      : !e.time_start && kwh > 0 && Math.abs(e.kwh - kwh) <= kwh * 0.1)) || null;
}
const sessionOf = (r) => Object.fromEntries(SESSION_KEYS.filter((k) => r?.[k]).map((k) => [k, r[k]]));

/** The entry only recognised from the car, still to be confirmed, that this one may really be:
 * of that day, or of the last 12 hours for one entered today. */
function recognised(kind, date, session) {
  const lately = (e) => date === todayIso() && Date.now() - new Date(e.ended_at || e.created) < 12 * 3600e3;
  const found = ctx.state.ov.entries.filter((e) => e.confirm && e.source === "auto" && e.kind === kind && (e.date === date || e.start_date === date || lately(e)));
  const asked = session?.time_start ? new Date(`${date}T${session.time_start}`) : null;
  const away = (e) => (asked ? Math.abs(new Date(e.started_at || e.created) - asked) : -new Date(e.created));
  return found.sort((a, b) => away(a) - away(b))[0] || null;
}

/** Values read from a receipt go only where nothing was entered. Returns how many. */
function fillEmpty(f, r) {
  const v = f.values;
  let filled = 0;
  const put = (key, value) => { v[key] = value; f.read.add(key); f.missing.delete(key); filled++; };
  const qty = f.kind === "refuel" ? r.liters : r.kwh;
  if (r.kind === f.kind && !v.qty && qty) put("qty", qty);
  if (r.kind === f.kind && (!v.total || (!f.totalTyped && f.unitPrice > 0)) && r.total_cost != null) { put("total", r.total_cost); f.totalTyped = true; }
  if ((!v.station || v.station === f.suggested) && r.station) put("station", r.station);
  if (!f.dateTyped && v.date === todayIso() && r.date && r.date !== v.date) put("date", r.date);
  if (!v.note && r.fuel) v.note = r.fuel;
  if (r.kind === f.kind) f.session = { ...f.session, ...sessionOf(r) };
  return filled;
}

function openForm(sheet, init) {
  const f = {
    mode: "add", kind: "refuel", location: "public", read: new Set(), missing: new Set(), image: null, scan: false, allowKind: false,
    ...init,
    values: { date: todayIso(), qty: "", total: "", km: "", station: "", note: "", ...(init.values || {}) },
  };
  if (f.mode === "add" && f.values.card === undefined) f.values.card = f.kind === "charge" && !f.scan ? ctx.state.ov.usual_card || "" : "";
  if (f.mode === "add" && !f.values.station && !init.values?.station) {
    f.values.station = lastStation(f.kind);
    f.suggested = f.values.station;   // only a proposal: a photo may replace it
  }
  const render = () => {
    setSheet(sheet, formHtml(f));
    const form = $("form", sheet.el);
    const priceLine = () => {
      const q = parseNum($("#f_qty", sheet.el).value), c = parseNum($("#f_total", sheet.el).value);
      // a charge has its own field for the price per kWh; a refuel says it under the form
      $("#priceLine", sheet.el).textContent = f.kind === "refuel" && q > 0 && c > 0 ? t("price_l", { p: num(c / q, 3) }) : "";
      const unit = $("#f_unit", sheet.el);
      const fix = $("#asPrice", sheet.el);
      if (fix) {
        const likely = f.kind === "charge" && !f.unitTyped && isPrice(q, c, ctx.state.ov.electricity_price);
        fix.innerHTML = likely ? `<div class="note warn">${esc(t("as_price_q", { price: num(c, 3) }))}
          <div class="btns"><button type="button" class="btn ghost">${esc(t("as_price_btn", { total: eur(Number(totalOf(q, c)), 2) }))}</button></div></div>` : "";
        if (likely) $("button", fix).onclick = () => usePrice(c);
      }
      if (unit && !f.unitTyped) unit.value = unitOf({ qty: $("#f_qty", sheet.el).value, total: $("#f_total", sheet.el).value });
    };
    /** What was typed as the total is the price per kWh. */
    const usePrice = (price) => {
      $("#f_unit", sheet.el).value = String(price);
      f.unitTyped = f.totalTyped = true;
      fromUnit();
      priceLine();
      buzz(6);
    };
    const fromUnit = () => { $("#f_total", sheet.el).value = totalOf($("#f_qty", sheet.el).value, $("#f_unit", sheet.el).value); };
    const keep = () => f.totalTyped || f.read.has("total");   // typed over, or from the receipt
    const total = () => {   // from a card, or a price from the map: the total follows until typed over
      const charge = f.kind === "charge";
      if (charge && f.location === "home") return;
      const card = charge ? cardPreview(ctx.state.ov, f, sheet.el) : false;
      if (keep() || (card === false && !(f.unitPrice > 0))) return;
      const q = parseNum($("#f_qty", sheet.el).value);
      const cost = card ? card.cost : card === false && q > 0 ? Math.round(q * f.unitPrice * 100) / 100 : null;
      $("#f_total", sheet.el).value = cost != null ? cost.toFixed(2) : "";
    };
    form.addEventListener("input", (e) => {
      if (e.target.id === "f_photo") return;
      e.target.closest(".field")?.classList.remove("read", "missing", "bad");
      if (e.target.id === "f_total") { f.totalTyped = e.target.value !== ""; f.unitTyped = false; }
      if (e.target.id === "f_unit") {
        f.unitTyped = f.totalTyped = e.target.value !== "";
        fromUnit();
        $("#f_total", sheet.el).closest(".field").classList.remove("read", "missing", "bad");
      } else if (e.target.id === "f_qty" && f.unitTyped) fromUnit();
      if (e.target.id === "f_date") f.dateTyped = true;
      if (e.target.id === "f_station") cardAuto(ctx.state.ov, f, sheet.el);
      if (["f_qty", "f_station", "f_duration_min", "f_penalty_per_min", "f_grace_min", "f_total", "f_unit"].includes(e.target.id)) total();
      priceLine();
    });
    const select = $("#f_card", sheet.el);
    if (select) select.onchange = () => {
      collect(sheet, f);
      if (!f.values.card && f.values.hadCard && !keep()) f.values.total = "";
      buzz(6); render();
    };
    if (f.kind === "charge") cardAuto(ctx.state.ov, f, sheet.el);
    total();
    const photo = $("#f_photo", sheet.el);
    if (photo) photo.onchange = () => { if (photo.files[0]) takePhoto(photo.files[0]); };
    priceLine();
    sheet.el.querySelectorAll("[data-seg] button").forEach((b) => (b.onclick = () => {
      collect(sheet, f);
      const seg = b.parentElement.dataset.seg;
      if (seg === "card_network" || seg === "current") {
        f.values[seg] = b.dataset.v;
        (f.chosen ||= new Set()).add(seg);
      } else if (seg === "kind") {
        f.kind = b.dataset.v;
        if (f.mode === "add" && !f.read.has("station")) f.values.station = lastStation(f.kind);
        f.read.delete("qty"); f.missing.delete("qty");
      } else f.location = b.dataset.v;
      buzz(6); render();
    }));
    // only the buttons change: the rest of the form stays as typed
    const icons = [...sheet.el.querySelectorAll("[data-icon]")];
    icons.forEach((b) => (b.onclick = () => {
      f.values.icon = b.dataset.icon;
      icons.forEach((o) => { o.classList.toggle("on", o === b); o.setAttribute("aria-pressed", o === b); });
      buzz(6);
    }));
    form.onsubmit = (e) => { e.preventDefault(); if (!f.photoBusy) submit(sheet, f); };
  };
  /** "Receipt photo": attach it, and fill in what is still empty with what can be read. */
  const takePhoto = async (file) => {
    collect(sheet, f);
    f.photoBusy = true; render(); buzz(8);
    try {
      const { image, result, why } = await uploadPhoto(file, true);
      collect(sheet, f);
      f.image = image;
      const filled = result ? fillEmpty(f, result) : 0;
      toast(why ? `${t("photo_attached")} · ${why}` : t(filled ? "photo_read" : "photo_attached"));
    } catch (e) { photoFailed(e); }
    f.photoBusy = false;
    if (sheet.el.isConnected) render();
  };
  render();
}

async function submit(sheet, f) {
  collect(sheet, f);
  const v = f.values, refuel = f.kind === "refuel", home = !refuel && f.location === "home";
  const qty = parseNum(v.qty), total = parseNum(v.total), km = parseNum(v.km);
  const price = refuel ? 0 : emptyPrice(home);
  const card = !refuel && !home && !!v.card;
  const preview = card ? cardPreview(ctx.state.ov, f, sheet.el) : false;
  const byCard = card && !f.totalTyped && !f.read.has("total");   // Home Assistant works it out
  const owed = f.unpriced && !byCard;   // recognised without a cost: it needs one now (0: free)
  const optional = !owed && (home || price > 0 || (card && (!byCard || !!preview)));
  const bad = [];
  if (!(qty > 0)) bad.push("qty");
  if (!optional && !(owed ? total >= 0 : total > 0)) bad.push("total");
  if (optional && v.total !== "" && !(total >= 0)) bad.push("total");
  if (!v.date) bad.push("date");
  const level = parseNum(v.level);
  const noLevel = String(v.level ?? "").trim() === "";
  if (!refuel && f.unitTyped && !(parseNum(v.unit) >= 0)) bad.push("unit");
  if (refuel && !noLevel && !(level >= 0 && level <= 100)) bad.push("level");
  $$(".field", sheet.el).forEach((el) => el.classList.toggle("bad", bad.includes(el.dataset.f)));
  if (bad.length) { buzz([20, 30, 20]); sheet.el.classList.remove("shake"); void sheet.el.offsetWidth; $("form", sheet.el).classList.add("shake"); toast(t("err_required")); return; }

  const station = home ? null : (v.station || "").trim() || null;
  const odometer = Number.isFinite(km) && km > 0 ? km : null;
  const data = { [refuel ? "liters" : "kwh"]: qty, date: v.date, station, odometer };
  if (!byCard && (!optional || Number.isFinite(total))) data.total_cost = total;
  if (!refuel) Object.assign(data, { location: f.location }, cardData(f, home), home ? {} : f.session);
  if (!refuel && !f.unitTyped && isPrice(qty, data.total_cost, ctx.state.ov.electricity_price)) {
    const whole = Number(totalOf(qty, data.total_cost));
    const asPrice = await confirmDialog({
      title: t("as_price_title"), ok: t("as_price_ok"), no: t("as_price_no"), danger: false,
      text: t("as_price_text", { price: num(data.total_cost, 3), kwh: num(qty, 2), total: eur(whole, 2), typed: eur(data.total_cost, 2) }),
    });
    if (asPrice === null) return;
    if (asPrice) data.total_cost = whole;
  } else if (!refuel && data.total_cost > 0 && data.total_cost / qty < LOW_PER_KWH) {
    const yes = await confirmDialog({
      title: t("low_q"), ok: t("low_ok"),
      text: t("low_text", { total: eur(data.total_cost, 2), kwh: num(qty, 2), price: num(data.total_cost / qty, 3) }),
    });
    if (!yes) return;
  }
  if (!refuel && (v.icon || f.mode === "edit")) data.icon = v.icon || null;   // empty on a change: take it away
  let into = null;   // the charge this receipt completes
  if (f.mode === "add" && !refuel && !home && f.session?.receipt_read) {
    const same = sameCharge(v.date, f.session, qty);
    if (same) {
      const yes = await confirmDialog({
        title: t("update_q", { time: same.time_start || f.session.time_start || dateLabel(same.date) }),
        text: t("update_text"), ok: t("update_yes"), no: t("update_no"), danger: false,
      });
      if (yes === null) return;
      if (yes) into = same;
    }
  }
  if (f.mode === "add" && !into) {
    const auto = recognised(f.kind, v.date, f.session);
    if (auto) {
      const yes = await confirmDialog({
        title: t(refuel ? "replace_q_fuel" : "replace_q", { time: clockLabel(auto.started_at || auto.created) }),
        text: t("replace_text"), ok: t("replace_yes"), no: t("replace_no"), danger: false,
      });
      if (yes === null) return;
      if (yes) data.replace = auto.id;
      else if (!refuel) data.separate = true;
    }
  }
  const btn = $("#save", sheet.el);
  btn.disabled = true;
  try {
    if (f.mode === "edit") {
      if (!byCard && optional && !Number.isFinite(total)) data.total_cost = Math.round(qty * price * 100) / 100;
      if (f.newImage) data.image = f.newImage;
      if (refuel) data.level_after = noLevel ? null : level;
      await service("update_entry", { entry_id: f.id, ...data });
      if (f.newImage) forgetReceipt(f.id);
    } else if (into) {
      for (const k of ["station", "odometer"]) if (data[k] === null) delete data[k];   // what it has stays
      await service("update_entry", { entry_id: into.id, ...data });
    } else {
      if (f.image) data.image = f.image;
      if (v.note && refuel) data.note = v.note;
      if (station === null) delete data.station;
      if (odometer === null) delete data.odometer;
      if (refuel && !noLevel) data.level_after = level;
      if (f.place && !home) Object.assign(data, f.place);
      else if (!home && v.date === todayIso() && !ctx.state.ov.car_position) {
        // entered today away from home and the car cannot say where it is: the phone may, if allowed
        const here = await myPosition(6000);
        if (here) Object.assign(data, { phone_latitude: here.latitude, phone_longitude: here.longitude });
      }
      await service(refuel ? "add_refuel" : "add_charge", data);
    }
  } catch (e) {
    btn.disabled = false;
    if (e instanceof LoginRequired) return ctx.relogin();
    toast(t("save_error", { msg: errorText(e.message) }));
    return;
  }
  buzz([12, 40, 12]);
  closeAllSheets();
  toast(t("saved_toast"));
  await ctx.refresh();
}

// ------------------------------------------------------------------- details
/** Where an entry away from home happened: the button to put it on the map, and the question
 * about a place that was only found by the station's name. */
function placeHtml(e) {
  if (e.kind === "charge" && e.location === "home") return "";
  const known = e.latitude != null && e.longitude != null;
  const see = known ? `<a class="seeplace" target="_blank" rel="noopener" href="https://www.openstreetmap.org/?mlat=${Number(e.latitude)}&mlon=${Number(e.longitude)}#map=17/${Number(e.latitude)}/${Number(e.longitude)}">${esc(t("place_see"))}</a>` : "";
  const ask = known && e.place_guess ? `<div class="note ask" id="placeask"><b>📍 ${esc(t("place_ask"))}</b>${esc(t("place_ask_text"))} ${see}
    ${ctx.state.perm === "edit" ? `<div class="btns two"><button class="btn" id="d_place_yes">✓ ${esc(t("place_yes"))}</button><button class="btn ghost" id="d_place_no">✕ ${esc(t("place_no"))}</button></div>` : ""}</div>`
    : known ? `<div class="muted placeline">📍 ${esc(t("place_saved"))} · ${see}</div>` : "";
  return `${ask}${ctx.state.perm === "edit" ? `<div class="btns"><button class="btn ghost" id="d_place">📍 ${esc(t(known ? "map_move" : "map_put"))}</button></div>` : ""}`;
}

/** "Where did you charge?": a name for a place no source knows; the next time it is there. */
export function askWhere(id) {
  buzz(5);
  const sheet = openSheet(`<h2>${esc(t("where_title"))}</h2><p class="muted">${esc(t("where_hint"))}</p>
    <form class="form" id="whereform" novalidate><div class="field"><label for="w_name">${esc(t("where_label"))}</label><input id="w_name" maxlength="80" autocomplete="off"></div>
    <div class="btns"><button class="btn" type="submit" id="where-save">${esc(t("save"))}</button></div></form>`);
  $("#whereform", sheet.el).onsubmit = async (ev) => {
    ev.preventDefault();
    const station = $("#w_name", sheet.el).value.trim();
    if (!station) return toast(t("err_required"));
    try { await service("update_entry", { entry_id: id, station }); }
    catch (err) { if (err instanceof LoginRequired) return ctx.relogin(); return toast(t("save_error", { msg: errorText(err.message) })); }
    buzz([12, 40, 12]);
    sheet.close();
    toast(t("saved_toast"));
    await ctx.refresh();
  };
}

/** What a recognised entry rests on: the battery's readings and where its price is from. */
function estimateRows(e) {
  const price = e.price != null ? `${num(e.price, 3)} ${symbol()}/kWh` : "";
  return [
    e.estimated && e.soc && [t("est_label"), t("est_soc", { a: num(e.soc[0], 0), b: num(e.soc[1], 0) })],
    e.price_source && [t("est_price"), esc(t(`price_${e.price_source}`, { price }))],
    e.time_start && [t("f_session"), esc([e.time_start, e.time_end].filter(Boolean).join(" – "))],
    e.evse_id && [t("f_evse"), esc(e.evse_id)],
    e.receipt_no && [t("f_receipt_no"), `<span id="d_receiptno">${esc(e.receipt_no)}</span>`],
  ];
}

/** The buttons under an entry still to be confirmed. */
export async function entryAction(m, action) {
  const e = m.entry;
  if (action === "edit" || (action === "confirm" && e.unpriced)) return openDetail(m, { edit: true });
  if (action === "delete") {
    const yes = await confirmDialog({ title: t("confirm_delete"), text: t("confirm_delete_text"), ok: t("delete") });
    if (!yes) return;
  }
  try { await service(action === "delete" ? "delete_entry" : "update_entry", { entry_id: e.id }); }
  catch (err) { if (err instanceof LoginRequired) return ctx.relogin(); return toast(t("save_error", { msg: errorText(err.message) })); }
  buzz([10, 30, 10]);
  toast(t(action === "delete" ? "deleted" : "saved_toast"));
  await ctx.refresh();
}

/** 057b1: what a litre of the other car's fuel cost at this entry, correctable by hand. */
function refPriceHtml(e) {
  const s = ctx.state.ov.summary, p = e.ref_price;
  if (!s.ref_price_auto || !p) return "";
  const what = t("price_that_day", { fuel: t(`fuel_${s.ref_fuel}`), price: eur(p.price, 2) });
  const how = p.basis === "market" ? t("price_market", { n: p.stations, c: p.country || "?" }) : t(`price_${p.basis}`);
  const edit = ctx.state.perm === "edit" ? `<div class="btns two"><input id="d_refval" inputmode="decimal" value="${p.price}" aria-label="${esc(what)}"><button class="btn ghost" id="d_refsave">${esc(t("price_save"))}</button></div>` : "";
  return `<div class="note" id="d_refprice">${esc(`${what}, ${how}`)}${p.attribution ? `<div class="muted">${esc(p.attribution)}</div>` : ""}${edit}</div>`;
}

/** "Entered twice?": one entry or both. */
export async function settleDouble(auto, other, merge) {
  try { await service("settle_double", { entry_id: auto, other_id: other, merge }); }
  catch (err) { if (err instanceof LoginRequired) return ctx.relogin(); return toast(t("save_error", { msg: errorText(err.message) })); }
  buzz([10, 30, 10]);
  toast(t("saved_toast"));
  await ctx.refresh();
}

export function openDetail(m, { edit: editNow = false } = {}) {
  const e = m.entry;
  const refuel = e.kind === "refuel", home = e.location === "home";
  const mark = !refuel && CHARGE_ICONS[e.icon] ? `${CHARGE_ICONS[e.icon]} ` : "";
  const title = mark + (refuel ? e.station || t("refuel") : home ? e.place || t("charge_home") : e.station || t("charge"));
  const qty = refuel ? `${num(e.liters, 2)} L` : `${num(e.kwh, 2)} kWh`;
  const unit = e.unpriced ? "—" : `${eur(e.total_cost / (refuel ? e.liters : e.kwh), 3)}/${refuel ? "L" : "kWh"}`;
  const rows = [
    [t("f_date"), dateLabel(e.date)],
    e.station && [t("f_station"), esc(e.station)],
    [refuel ? t("f_liters") : t("f_kwh"), qty],
    [`${symbol()}/${refuel ? "L" : "kWh"}`, unit],
    !refuel && [t("f_place"), home ? t("place_home") : t("place_public")],
    ...cardRows(e).map(([k, val]) => [esc(k), esc(val)]),
    ...estimateRows(e),
    e.odometer && [t("f_km"), `${num(e.odometer, 0)} km`],
    refuel && e.level_after != null && [t("f_level"), `${num(e.level_after, 0)} %`],
    e.note && [refuel ? t("f_fuel_name") : t("f_note"), esc(e.note)],
    [" ", e.source === "receipt" ? `🧾 ${t("source_receipt")}` : e.source === "auto" ? `🚙 ${t("source_auto")}${e.confirm ? ` · ${t("to_confirm")}` : ""}` : t("source_manual")],
  ].filter(Boolean);
  const sheet = openSheet(`<h2>${esc(title)}</h2>
    <div class="detail-amount">${e.unpriced ? "—" : eur(e.total_cost, 2)}</div>
    ${e.unpriced ? `<div class="note warn" id="d_unpriced">${esc(t("unpriced_hint"))}</div>` : ""}
    ${e.check === "small" ? `<div class="note warn" id="d_small">${esc(t("small_hint"))}</div>` : ""}
    <div id="receipt"></div>
    ${e.receipt_read === "pdf" ? `<div class="note pdfread" id="d_pdfread">📄 ${esc(t("pdf_read_note"))}</div>` : ""}
    <div class="kv">${rows.map(([k, val]) => `<div><span>${k}</span><span>${val}</span></div>`).join("")}</div>
    ${refPriceHtml(e)}
    ${placeHtml(e)}
    ${e.ask_station && !e.station && ctx.state.perm === "edit" ? `<div class="note ask" id="d_where"><b>${esc(t("where_title"))}</b>${esc(t("where_hint"))}<div class="btns"><button class="btn" id="d_name">✏️ ${esc(t("where_name"))}</button></div></div>` : ""}
    ${ctx.state.perm === "edit" ? `${e.confirm ? `<div class="btns two"><label class="btn" id="receipt-add">📷 ${esc(t("add_receipt"))}<input class="vh" id="d_photo" type="file" accept="image/*,application/pdf" aria-label="${esc(t("add_receipt"))}"></label>
      <button class="btn ghost" id="fine">${esc(t("confirm_ok"))}</button></div>`
      : `<div class="btns ${e.has_image ? "two" : ""}"><label class="btn ghost">📷 ${esc(t(e.has_image ? "photo_change" : "photo_add"))}<input class="vh" id="d_photo" type="file" accept="image/*,application/pdf" aria-label="${esc(t(e.has_image ? "photo_change" : "photo_add"))}"></label>
      ${e.has_image ? `<button class="btn ghost" id="d_nophoto">${esc(t("photo_remove"))}</button>` : ""}</div>`}${refuel ? "" : `<div class="btns"><label class="btn ghost" id="pdf-attach">📄 ${esc(t("pdf_attach"))}<input class="vh" id="d_pdf" type="file" accept="application/pdf" aria-label="${esc(t("pdf_attach"))}"></label></div>`}<div class="btns two"><button class="btn ghost" id="edit">✏️ ${esc(t("edit"))}</button><button class="btn danger" id="del">🗑️ ${esc(t("delete"))}</button></div>` : ""}`);
  if (e.has_image) {
    receiptUrl(e.id).then((url) => {
      if (!url) return;
      $("#receipt", sheet.el).innerHTML = `<img class="receipt-thumb" alt="${esc(t("detail_receipt"))}" src="${url}"><div class="receipt-cap">${esc(t("detail_zoom"))}</div>`;
      $("#receipt img", sheet.el).onclick = () => viewImage(url);
    });
  }
  const litre = $("#d_refsave", sheet.el);
  if (litre) litre.onclick = () => {
    const value = parseFloat($("#d_refval", sheet.el).value.replace(",", "."));
    if (value > 0) change({ ref_price: value }, t("price_saved"));
  };
  const name = $("#d_name", sheet.el);
  if (name) name.onclick = () => { sheet.close(); askWhere(e.id); };
  if (ctx.state.perm === "edit") {
  const current = () => ({ date: e.date, qty: refuel ? e.liters : e.kwh, total: e.unpriced ? "" : e.total_cost, km: e.odometer ?? "", station: e.station || "", note: e.note || "", icon: e.icon || "",
    ...Object.fromEntries(CARD_KEYS.map((k) => [k, e[k] ?? ""])), hadCard: !!e.card });
  const edit = (extra = {}) => openForm(sheet, { mode: "edit", id: e.id, kind: e.kind, location: e.location || "public", image: e.image, values: current(),
    before: current(), chosen: new Set(e.card ? ["card_network", "current"] : []),
    totalTyped: !e.unpriced && (!!e.image || (!e.card_cost && (e.priced ?? e.source !== "auto"))), unpriced: !!e.unpriced, ...extra });   // what was paid stays
  $("#edit", sheet.el).onclick = () => edit();
  const change = async (data, message) => {
    try { await service("update_entry", { entry_id: e.id, ...data }); }
    catch (err) { if (err instanceof LoginRequired) return ctx.relogin(); toast(t("save_error", { msg: errorText(err.message) })); return; }
    if ("image" in data) forgetReceipt(e.id);
    buzz([10, 30, 10]);
    sheet.close();
    toast(message);
    await ctx.refresh();
  };
  const onMap = $("#d_place", sheet.el);
  if (onMap) onMap.onclick = () => { sheet.close(); ctx.putOnMap(e); };
  const yes = $("#d_place_yes", sheet.el), no = $("#d_place_no", sheet.el);
  if (yes) yes.onclick = async () => { if (await ctx.savePlace(e.id, e.latitude, e.longitude)) sheet.close(); };
  if (no) no.onclick = async () => { if (await ctx.savePlace(e.id, null, null)) { sheet.close(); ctx.putOnMap(e); } };
  const fine = $("#fine", sheet.el);
  if (fine) fine.onclick = () => (e.unpriced ? edit() : change({}, t("saved_toast")));
  /** "Attach PDF": the receipt is read, its numbers go into the entry, the file is not kept. */
  const attachPdf = async (file) => {
    if (!isPdf(file)) return toast(t("pdf_only"));
    toast(t("photo_reading"));
    let r;
    try { r = (await uploadPhoto(file, true)).result; }
    catch (err) { return photoFailed(err); }
    if (!r) return toast(t("photo_failed", { msg: "" }));
    if (r.duplicate && r.duplicate.id !== e.id) return alreadyKnown(sheet, r.duplicate);
    if (r.kind !== e.kind) return toast(t("pdf_other_kind"));
    const values = current();
    const read = new Set();
    for (const [key, value] of [["qty", r.kwh], ["total", r.total_cost], ["station", r.station], ["date", r.date]]) if (value != null && value !== "") { values[key] = value; read.add(key); }
    edit({ values, read, session: { ...sessionOf(r), receipt_read: "pdf" }, totalTyped: r.total_cost != null || !e.unpriced, unpriced: e.unpriced && r.total_cost == null });
  };
  $("#d_pdf", sheet.el)?.addEventListener("change", (ev) => { const file = ev.target.files[0]; if (file) attachPdf(file); });
  $("#d_photo", sheet.el).onchange = async (ev) => {
    const file = ev.target.files[0];
    if (!file) return;
    if (isPdf(file) && !e.confirm) return refuel ? toast(t("pdf_other_kind")) : attachPdf(file);   // a PDF is read, never kept
    toast(t("photo_reading"));
    let photo;
    try { photo = await uploadPhoto(file, !!e.confirm); }
    catch (err) { return photoFailed(err); }
    if (!e.confirm) return change({ image: photo.image }, t("photo_attached"));
    // a recognised charge is an estimate: the receipt's numbers take its place, to be checked
    if (photo.result?.duplicate && photo.result.duplicate.id !== e.id) return alreadyKnown(sheet, photo.result.duplicate);
    const r = photo.result?.kind === e.kind ? photo.result : null;
    const values = current();
    const read = new Set();
    for (const [key, value] of [["qty", r?.kwh], ["total", r?.total_cost], ["station", r?.station]]) if (value != null && value !== "") { values[key] = value; read.add(key); }
    edit({ values, read, newImage: photo.image, session: sessionOf(r) });
  };
  const noPhoto = $("#d_nophoto", sheet.el);
  if (noPhoto) noPhoto.onclick = async () => {
    const yes = await confirmDialog({ title: t("photo_remove_q"), text: t("photo_remove_text"), ok: t("photo_remove") });
    if (yes) change({ image: null }, t("saved_toast"));
  };
  $("#del", sheet.el).onclick = async () => {
    const yes = await confirmDialog({ title: t("confirm_delete"), text: t("confirm_delete_text"), ok: t("delete") });
    if (!yes) return;
    try { await service("delete_entry", { entry_id: e.id }); }
    catch (err) { if (err instanceof LoginRequired) return ctx.relogin(); toast(t("save_error", { msg: errorText(err.message) })); return; }
    forgetReceipt(e.id);
    buzz([10, 30, 10]);
    sheet.close();
    toast(t("deleted"));
    await ctx.refresh();
  };
  if (editNow) edit();
  }
}
