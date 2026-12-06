/* "Search a place or an address" above the map, with the filters' button: suggestions while typing, the last destinations and
 * the favourites. The words go to Home Assistant, which asks Photon; nothing is asked while nobody
 * types. Destinations and favourites are kept in this browser only. */

import { mapsUrl } from "./open.js?v=__VERSION__";
import * as auth from "./auth.js?v=__VERSION__";
import { LoginRequired } from "./auth.js?v=__VERSION__";
import { t } from "./i18n.js?v=__VERSION__";
import { $, esc } from "./ui.js?v=__VERSION__";

const WAIT = 400;          // after the last letter
const LETTERS = 3;
const RECENT = "car_costs_places_recent", SAVED = "car_costs_places_saved";
const KEEP = { [RECENT]: 5, [SAVED]: 30 };

// ---------------------------------------------------------- kept on this device
const kept = {};
const isPlace = (p) => p && typeof p.name === "string" && Number.isFinite(p.lat) && Number.isFinite(p.lon);
function list(key) {
  if (!kept[key]) {
    try { kept[key] = JSON.parse(localStorage.getItem(key) || "[]").filter(isPlace).slice(0, KEEP[key]); }
    catch { kept[key] = []; }
  }
  return kept[key];
}
function keep(key, places) {
  kept[key] = places.slice(0, KEEP[key]);
  try { localStorage.setItem(key, JSON.stringify(kept[key])); } catch { /* storage blocked: until the page closes */ }
}
const spot = (p) => `${p.lat.toFixed(5)},${p.lon.toFixed(5)}`;
const plain = (p) => ({ name: String(p.name).slice(0, 80), detail: String(p.detail || "").slice(0, 120), lat: p.lat, lon: p.lon });
const without = (key, p) => list(key).filter((o) => spot(o) !== spot(p));

export const isSaved = (p) => p.lat != null && list(SAVED).some((o) => spot(o) === spot(p));
/** In or out of the favourites; says whether it is in now. */
export function toggleSaved(p) {
  const on = !isSaved(p);
  keep(SAVED, on ? [plain(p), ...list(SAVED)] : without(SAVED, p));
  if (box) render();
  return on;
}

/** Navigation to a spot: the maps app chosen on this phone (0.5 rc 4), else Apple's maps on
 * Apple's devices and Google's on the others. */
export const takeMeUrl = (p) => mapsUrl(p.lat, p.lon);

// --------------------------------------------------------------------- the box
let box = null, hooks = null;
let words = "", found = null, failed = false, open = false, job = 0, timer = 0;

const input = () => $("input", box);
const panel = () => $("#placelist", box);

function row(from, p, i, icon) {
  return `<div class="psrow"><button type="button" class="row" data-pick="${from}:${i}"><div class="badge">${icon}</div><div class="m"><div class="t">${esc(p.name)}</div><div class="d">${p.kind ? `<span class="pskind">${esc(t("place_" + p.kind))}</span>` : ""}${esc(p.detail)}</div></div></button>
    ${from === "found" ? "" : `<button type="button" class="psdrop" data-drop="${from}:${i}" aria-label="${esc(t("search_remove"))}" title="${esc(t("search_remove"))}">✕</button>`}</div>`;
}
const say = (key) => `<div class="empty">${esc(t(key))}</div>`;

function content() {
  if (words.length >= LETTERS) {
    if (failed) return say("search_failed");
    if (!found) return say("search_wait");
    return `${found.length ? found.map((p, i) => row("found", p, i, "📍")).join("") : say("search_none")}
      <div class="pscredit">${esc(t("search_by"))} <a href="https://photon.komoot.io/" target="_blank" rel="noopener">Photon</a> · © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a></div>`;
  }
  const saved = list(SAVED), recent = list(RECENT);
  const head = (key, wipe) => `<div class="pshead"><span>${esc(t(key))}</span>${wipe ? `<button type="button" data-wipe>${esc(t("search_wipe"))}</button>` : ""}</div>`;
  return [words ? say("search_short") : "",
    saved.length ? head("search_saved") + saved.map((p, i) => row("saved", p, i, "⭐")).join("") : "",
    recent.length ? head("search_recent", true) + recent.map((p, i) => row("recent", p, i, "🕘")).join("") : ""].join("");
}

function render() {
  const html = open ? content() : "";
  panel().hidden = !html;
  panel().innerHTML = html;
  $("[data-clear]", box).hidden = !input().value;
}

function close() {
  if (!open) return;
  open = false;
  render();
}

async function ask() {
  clearTimeout(timer);
  const mine = ++job;
  try {
    const body = await auth.apiJson("/api/car_costs/places", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ q: words }),
    });
    if (mine !== job) return;
    found = (body.places || []).filter(isPlace);
    failed = !!body.failed;
  } catch (e) {
    if (mine !== job) return;
    if (e instanceof LoginRequired) return hooks.relogin();
    failed = true;
  }
  render();
}

function typed() {
  const now = input().value.replace(/\s+/g, " ").trim().slice(0, 100);
  open = true;
  if (now !== words || failed) {
    words = now;
    job++;                                  // an answer on its way is about older words
    clearTimeout(timer);
    found = null; failed = false;
    if (words.length >= LETTERS) timer = setTimeout(ask, WAIT);
  }
  render();
}

function empty() {
  input().value = "";
  typed();
}

function pick(place) {
  keep(RECENT, [plain(place), ...without(RECENT, place)]);
  empty();
  close();
  input().blur();
  hooks.go(plain(place));
}

function tap(e) {
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  if (d.filters !== undefined) { close(); input().blur(); return hooks.filters(); }
  const from = (value) => { const [name, i] = value.split(":"); return [name, { found, saved: list(SAVED), recent: list(RECENT) }[name]?.[Number(i)]]; };
  if (d.clear !== undefined) { empty(); return input().focus(); }
  if (d.wipe !== undefined) { keep(RECENT, []); return render(); }
  if (d.drop) {
    const [name, p] = from(d.drop);
    if (!p) return;
    const key = name === "saved" ? SAVED : RECENT;
    keep(key, without(key, p));
    render();
    return hooks.changed();
  }
  if (d.pick) { const p = from(d.pick)[1]; if (p) pick(p); }
}

function build() {
  const el = document.createElement("form");
  el.id = "mapsearch";
  el.setAttribute("role", "search");
  el.noValidate = true;
  el.innerHTML = `<div class="searchbox glass"><span aria-hidden="true">🔍</span><input id="place_q" type="search" maxlength="100" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="search" aria-controls="placelist"><button type="button" data-clear hidden>✕</button><button type="button" class="fbtn" data-filters><span aria-hidden="true">⚙︎</span><b hidden></b></button></div>
    <div id="placelist" class="glass" hidden></div>`;
  el.addEventListener("click", tap);
  el.addEventListener("input", typed);
  el.addEventListener("focusin", (e) => { if (e.target.tagName === "INPUT" && !open) { open = true; render(); } });
  el.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    e.stopPropagation(); close(); input().blur();
  });
  el.addEventListener("submit", (e) => {
    e.preventDefault();
    if (found?.length) return pick(found[0]);
    if (words.length >= LETTERS) { found = null; failed = false; open = true; render(); ask(); }
  });
  document.addEventListener("pointerdown", (e) => { if (box.isConnected && !box.contains(e.target)) close(); });
  return el;
}

/** The one search box of the map, with what was typed. `go(place)`, `changed()`, `relogin()`. */
export function searchBox(h) {
  hooks = h;
  box ||= build();
  input().placeholder = t("search_ph");
  input().setAttribute("aria-label", t("search_ph"));
  $("[data-clear]", box).setAttribute("aria-label", t("search_clear"));
  $(".fbtn", box).title = t("filters");
  open = false;
  render();
  return box;
}
/** The number on the filters' button: how many choices differ from the usual ones. */
export function filterCount(n) {
  const button = box && $(".fbtn", box);
  if (!button) return;
  $("b", button).hidden = !n;
  $("b", button).textContent = n || "";
  button.setAttribute("aria-label", n ? `${t("filters")} (${n})` : t("filters"));
}
export const focusSearch = () => box && input().focus();
