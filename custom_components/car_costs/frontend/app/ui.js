/* Shared UI helpers: escaping, toast, haptics, bottom sheets, dialogs, receipt images. */

import { api } from "./auth.js?v=__VERSION__";
import { t } from "./i18n.js?v=__VERSION__";

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** "1.234,5", "1,234.5", "0,49" */
export function parseNum(value) {
  let s = String(value ?? "").trim().replace(/\s/g, "");
  if (!s) return NaN;
  const comma = s.lastIndexOf(","), dot = s.lastIndexOf(".");
  if (comma > -1 && dot > -1) s = comma > dot ? s.replace(/\./g, "").replace(",", ".") : s.replace(/,/g, "");
  else if (comma > -1) s = s.replace(",", ".");
  return Number(s);
}

export function buzz(ms = 8) { try { navigator.vibrate?.(ms); } catch { /* not supported */ } }

/** A refusal of the phone API is a short code: say it in the app's language. */
export function errorText(message) {
  const known = t(`err_${message}`);
  return known === `err_${message}` ? message : known;
}

let toastTimer;
export function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.add("in");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("in"), 2500);
}

// ------------------------------------------------------------------ sheets
const stack = [];

/** Handle + close button at the top of every sheet (the button is for mouse users: PC and tablet). */
export const sheetHead = () => `<div class="grab"></div><button class="x" type="button" data-close aria-label="${esc(t("close"))}">✕</button>`;

/** Open a bottom sheet. Returns {el, close}. Sheets can be stacked. */
export function openSheet(html, { onClose } = {}) {
  const backdrop = document.createElement("div");
  backdrop.className = "backdrop";
  const el = document.createElement("div");
  el.className = "sheet";
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-modal", "true");
  el.innerHTML = `${sheetHead()}${html}`;
  el.addEventListener("click", (e) => { if (e.target.closest("[data-close]")) sheet.close(); });
  const layer = $("#layer");
  layer.append(backdrop, el);
  document.body.classList.add("lock");
  const sheet = {
    el,
    close() {
      const i = stack.indexOf(sheet);
      if (i < 0) return;
      stack.splice(i, 1);
      backdrop.classList.remove("in"); el.classList.remove("in");
      setTimeout(() => { backdrop.remove(); el.remove(); }, 380);
      if (!stack.length) document.body.classList.remove("lock");
      onClose?.();
    },
  };
  stack.push(sheet);
  backdrop.onclick = () => sheet.close();
  // swipe down on the grab handle / header closes the sheet
  let y0 = null;
  el.addEventListener("touchstart", (e) => { if (el.scrollTop <= 0) y0 = e.touches[0].clientY; }, { passive: true });
  el.addEventListener("touchmove", (e) => {
    if (y0 == null) return;
    const dy = e.touches[0].clientY - y0;
    if (dy > 0) el.style.transform = `translate(-50%,${dy}px)`;
  }, { passive: true });
  el.addEventListener("touchend", (e) => {
    if (y0 == null) return;
    const dy = e.changedTouches[0].clientY - y0;
    y0 = null; el.style.transform = "";
    if (dy > 110) sheet.close();
  });
  requestAnimationFrame(() => requestAnimationFrame(() => { backdrop.classList.add("in"); el.classList.add("in"); }));
  return sheet;
}
export const closeTopSheet = () => stack.at(-1)?.close();
export const closeAllSheets = () => [...stack].forEach((s) => s.close());
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeTopSheet(); });

/** Glass confirmation dialog. Resolves true/false. */
/** With `no` (a second answer, not just "cancel") a tap beside the dialog answers null. */
export function confirmDialog({ title, text, ok, no = "", danger = true }) {
  return new Promise((resolve) => {
    const backdrop = document.createElement("div");
    backdrop.className = "backdrop";
    backdrop.style.zIndex = 61;
    const box = document.createElement("div");
    box.className = "dialog glass";
    box.setAttribute("role", "alertdialog");
    box.innerHTML = `<h3>${esc(title)}</h3><p>${esc(text)}</p>
      <div class="btns two"><button class="btn ghost" data-r="0">${esc(no || t("cancel"))}</button>
      <button class="btn ${danger ? "danger" : ""}" data-r="1">${esc(ok)}</button></div>`;
    $("#layer").append(backdrop, box);
    const done = (v) => {
      backdrop.classList.remove("in"); box.classList.remove("in");
      setTimeout(() => { backdrop.remove(); box.remove(); }, 250);
      resolve(v);
    };
    backdrop.onclick = () => done(no ? null : false);
    box.onclick = (e) => { const b = e.target.closest("[data-r]"); if (b) done(b.dataset.r === "1"); };
    requestAnimationFrame(() => { backdrop.classList.add("in"); box.classList.add("in"); });
  });
}

// ------------------------------------------------------------ receipt images
const blobs = new Map();

/** Object URL of a receipt photo (needs the auth header, so <img src> alone cannot load it). */
export async function receiptUrl(entryId) {
  if (blobs.has(entryId)) return blobs.get(entryId);
  const job = (async () => {
    const res = await api(`/api/car_costs/image/${encodeURIComponent(entryId)}`);
    if (!res.ok) return null;
    return URL.createObjectURL(await res.blob());
  })().catch(() => null);
  blobs.set(entryId, job);
  const url = await job;
  if (!url) blobs.delete(entryId);
  return url;
}
export function forgetReceipt(entryId) {
  const p = blobs.get(entryId);
  blobs.delete(entryId);
  p?.then((u) => u && URL.revokeObjectURL(u));
}

/** Fill every <div data-img="id"> thumbnail that scrolls into view. */
const io = "IntersectionObserver" in window
  ? new IntersectionObserver((entries) => {
    for (const en of entries) {
      if (!en.isIntersecting) continue;
      io.unobserve(en.target);
      const id = en.target.dataset.img;
      receiptUrl(id).then((url) => { if (url) en.target.innerHTML = `<img alt="" src="${url}">`; });
    }
  }, { rootMargin: "200px" })
  : null;
export function loadThumbs(root = document) {
  $$("[data-img]", root).forEach((el) => (io ? io.observe(el) : receiptUrl(el.dataset.img).then((u) => u && (el.innerHTML = `<img alt="" src="${u}">`))));
}

export function viewImage(url) {
  const v = document.createElement("div");
  v.className = "viewer";
  v.innerHTML = `<img alt="" src="${url}">`;
  v.onclick = () => v.remove();
  $("#layer").append(v);
}

/** Resize a photo to at most `max` px and re-encode as JPEG. */
export async function shrinkImage(file, max = 1600, quality = 0.85) {
  let bitmap;
  try { bitmap = await createImageBitmap(file, { imageOrientation: "from-image" }); }
  catch {
    // Safari / HEIC fallbacks: draw through an <img>
    bitmap = await new Promise((resolve, reject) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
      img.onerror = reject;
      img.src = url;
    });
  }
  const w = bitmap.width || bitmap.naturalWidth, h = bitmap.height || bitmap.naturalHeight;
  const k = Math.min(1, max / Math.max(w, h));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(w * k); canvas.height = Math.round(h * k);
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) => canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("encode"))), "image/jpeg", quality));
}

// ------------------------------------------- 0.5.1 b2: the choices of Settings in glass
/** A list to choose from as a sheet from below: the entries, and a ✓ apart on the chosen one.
 * Resolves the value picked, or null. */
export function pickSheet({ title, options, value }) {
  return new Promise((resolve) => {
    const backdrop = document.createElement("div");
    backdrop.className = "backdrop";
    backdrop.style.zIndex = 61;
    const box = document.createElement("div");
    box.className = "sheet picksheet";
    box.style.zIndex = 62;
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", title);
    box.innerHTML = `<div class="grab"></div><h2>${esc(title)}</h2><div class="picklist glass" role="listbox">${options.map((o) => `<button type="button" class="pick" role="option" aria-selected="${o.value === value}" data-v="${esc(o.value)}"><span>${esc(o.label)}</span>${o.value === value ? `<b class="tick" aria-hidden="true">✓</b>` : ""}</button>`).join("")}</div>`;
    $("#layer").append(backdrop, box);
    const done = (v) => {
      backdrop.classList.remove("in"); box.classList.remove("in");
      document.removeEventListener("keydown", key);
      setTimeout(() => { backdrop.remove(); box.remove(); }, 300);
      resolve(v);
    };
    const key = (e) => { if (e.key === "Escape") done(null); };
    document.addEventListener("keydown", key);
    backdrop.onclick = () => done(null);
    box.onclick = (e) => { const b = e.target.closest("[data-v]"); if (b) done(b.dataset.v); };
    requestAnimationFrame(() => {
      backdrop.classList.add("in"); box.classList.add("in");
      (box.querySelector('[aria-selected="true"]') || box.querySelector(".pick"))?.focus({ preventScroll: true });
      const list = box.querySelector(".picklist"), on = box.querySelector('[aria-selected="true"]');
      if (on) list.scrollTop = on.offsetTop - list.clientHeight / 2 + on.offsetHeight / 2;
    });
  });
}

const labelOf = (select) => {
  if (select.dataset.title) return select.dataset.title;
  const own = select.id && document.querySelector(`label[for="${CSS.escape(select.id)}"]`);
  return (own?.textContent || select.closest(".row")?.querySelector(".k")?.textContent || "").trim();
};

/** The native lists of Settings become a glass button that opens pickSheet; the <select> stays,
 * hidden, so the "change" it sends is the same as before. */
export function glassSelects(root = document) {
  for (const select of root.querySelectorAll(".group select:not([data-glass])")) {
    select.dataset.glass = "1";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "gsel";
    button.setAttribute("aria-haspopup", "listbox");
    const show = () => {
      const chosen = select.options[select.selectedIndex];
      button.innerHTML = `<span>${esc(chosen ? chosen.textContent.trim() : "")}</span><i aria-hidden="true">⌄</i>`;
      button.setAttribute("aria-label", `${labelOf(select)}: ${chosen ? chosen.textContent.trim() : ""}`);
      button.disabled = select.disabled;
    };
    show();
    select.classList.add("gsrc");  // out of sight, still there for what reads it
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");
    select.after(button);
    select.addEventListener("change", show);
    button.onclick = async () => {
      const options = [...select.options].map((o) => ({ value: o.value, label: o.textContent.trim() }));
      const picked = await pickSheet({ title: labelOf(select), options, value: select.value });
      button.focus({ preventScroll: true });
      if (picked == null || picked === select.value) return;
      select.value = picked;
      select.dispatchEvent(new Event("change", { bubbles: true }));
    };
  }
}

/** Sliders that do not jump while the page is scrolled: a touch that turns into a scroll puts the
 * value back and sends nothing; only dragging the knob or a tap on the bar itself changes it. */
export function steadyRanges(root = document) {
  for (const range of root.querySelectorAll(".group input[type=range]:not([data-steady])")) {
    range.dataset.steady = "1";
    let start = null;
    range.addEventListener("pointerdown", (e) => { delete range.dataset.putBack; start = { value: range.value, x: e.clientX, y: e.clientY, moved: false }; });
    range.addEventListener("pointermove", (e) => {
      if (!start || start.moved) return;
      const dx = Math.abs(e.clientX - start.x), dy = Math.abs(e.clientY - start.y);
      if (dx > 6 || dy > 6) start.moved = dy > dx ? "scroll" : "drag";
      if (start.moved === "scroll") putBack(range, start);
    });
    // the browser took the touch to scroll the page
    range.addEventListener("pointercancel", () => { if (start) putBack(range, start); start = null; });
    range.addEventListener("pointerup", () => { start = null; });
    range.addEventListener("change", (e) => {
      if (range.dataset.putBack) { delete range.dataset.putBack; e.stopImmediatePropagation(); }
    }, true);
  }
}

function putBack(range, start) {
  if (range.value === start.value) return;
  range.value = start.value;
  range.dataset.putBack = "1";
  range.dispatchEvent(new Event("input", { bubbles: true }));
}

let watching = false;
/** Settings is drawn again and again: the lists and sliders are made glass and steady each time. */
export function watchSettings() {
  if (watching) return;
  watching = true;
  let queued = false;
  const run = () => { queued = false; glassSelects(); steadyRanges(); };
  new MutationObserver(() => { if (!queued) { queued = true; queueMicrotask(run); } })
    .observe(document.body, { childList: true, subtree: true });
  run();
}
