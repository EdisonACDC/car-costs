/* The app follows the integration, by itself.
 *
 * The running version is asked at start, whenever the app comes back to the front, and every 20
 * seconds while it is open. When Home Assistant has another one, the app updates and reloads by
 * itself (never while a form is open). While Home Assistant does not answer it is "restarting": the
 * app says so, keeps what it shows and asks again every 5 seconds. */

import * as auth from "./auth.js?v=__VERSION__";
import { t, lang } from "./i18n.js?v=__VERSION__";
import { $, esc, openSheet } from "./ui.js?v=__VERSION__";

export const APP_VERSION = "__VERSION__";

const EVERY = 20000;        // while the app is open
const RETRY = 5000;         // while Home Assistant does not answer
const LONG = 5 * 60000;     // after this it is no longer called a restart
const AGAIN = 5 * 60000;    // a reload that did not bring the new version is not repeated before
const GUARD = "car_costs_reload";
const SEEN = "car_costs_seen_version";
// read before anything is fetched: a phone that already had data is being updated, not installed
const USED_BEFORE = (() => { try { return !!localStorage.getItem("car_costs_cache"); } catch { return false; } })();

let hooks = { language() {}, down() {}, back() {} };
let downSince = 0, misses = 0, retry = null, running = null, wanted = "", gateway = false;

/** Something answered, only not Home Assistant's app yet: it is certainly starting. Without any
 * answer the phone may as well be away from it, so what is shown stays marked as offline. */
export const isStarting = () => downSince > 0 && gateway;
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** {version, language}; null without any answer, {starting} while Home Assistant is not ready. */
async function ask() {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 4000);
  try {
    const res = await fetch(`${auth.BASE}/api/car_costs/app/version`, { cache: "no-store", signal: ctl.signal });
    if (res.status === 404 || res.status >= 500) return { starting: true };
    return res.ok ? await res.json() : {};
  } catch { return null; }
  finally { clearTimeout(timer); }
}

/** Ask once (calls made while one is under way share it). True when Home Assistant answered. */
export function checkVersion() {
  return (running ||= run().finally(() => { running = null; }));
}

async function run() {
  const info = await ask();
  if (!info || info.starting) {
    gateway = !!info;
    if (!navigator.onLine) return false;               // the phone has no network: nothing to say about Home Assistant
    clearTimeout(retry);
    if (++misses < 2 && !downSince) { retry = setTimeout(checkVersion, 1500); return false; }   // one lost call is no restart
    downSince ||= Date.now();
    banner(t(Date.now() - downSince > LONG ? "ha_away" : "ha_restarting"));
    if (gateway) hooks.down();
    retry = setTimeout(checkVersion, RETRY);
    return false;
  }
  const was = downSince;
  misses = 0; downSince = 0; clearTimeout(retry); banner("");
  hooks.language(info.language);
  if (info.version && info.version !== APP_VERSION) update(info.version);
  else if (was) hooks.back();
  return true;
}

function banner(text) {
  let el = $("#ha-banner");
  if (!text) return el?.remove();
  if (!el) {
    el = document.createElement("div");
    el.id = "ha-banner"; el.className = "ha-banner"; el.setAttribute("role", "status");
    document.body.append(el);
  }
  el.innerHTML = `<span class="spin small" aria-hidden="true"></span><span>${esc(text)}</span>`;
}

// ------------------------------------------------------------------ updating
/** Something is being filled in: a sheet, a question, a photo, a field with the keyboard up.
 * A sheet that only tells something (data-passive) holds nothing back. */
const busy = () => !!document.querySelector("#layer .dialog, #layer .viewer")
  || [...document.querySelectorAll("#layer .sheet")].some((sheet) => !sheet.querySelector("[data-passive]"))
  || (document.activeElement?.matches("input:not([type=checkbox]):not([type=radio]), textarea") && !!document.activeElement.value);

function update(version) {
  if (wanted === version) return;
  try {
    const last = JSON.parse(sessionStorage.getItem(GUARD) || "null");
    if (last?.version === version && Date.now() - last.at < AGAIN) return;   // never a loop
  } catch { /* storage blocked */ }
  wanted = version;
  const when = () => (busy() ? setTimeout(when, 700) : apply(version));
  when();
}

async function apply(version) {
  const el = document.createElement("div");
  el.id = "updating"; el.className = "updating"; el.setAttribute("role", "status");
  el.innerHTML = `<div class="spin" aria-hidden="true"></div><b>${esc(t("updating", { v: version }))}</b>`;
  document.body.append(el);
  try { sessionStorage.setItem(GUARD, JSON.stringify({ version, at: Date.now() })); } catch { /* storage blocked */ }
  const clean = async () => {
    const registration = await navigator.serviceWorker?.getRegistration();
    if (registration) {
      await registration.update().catch(() => {});
      registration.waiting?.postMessage("SKIP_WAITING");
    }
    if ("caches" in window) await Promise.all((await caches.keys()).filter((k) => k !== `car-costs-${version}`).map((k) => caches.delete(k)));
  };
  await Promise.all([Promise.race([clean().catch(() => {}), pause(4000)]), pause(1000)]);
  location.reload();
}

function serviceWorker() {
  if (!("serviceWorker" in navigator) || auth.EMBEDDED) return;
  const had = !!navigator.serviceWorker.controller;
  let changed = false;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!had || changed) return;          // the first install is no update
    changed = true;
    checkVersion();                       // reloads (once) if this page is the old one
  });
  navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).then((registration) => {
    registration.waiting?.postMessage("SKIP_WAITING");
    registration.addEventListener("updatefound", () => {
      const worker = registration.installing;
      worker?.addEventListener("statechange", () => { if (worker.state === "installed" && navigator.serviceWorker.controller) worker.postMessage("SKIP_WAITING"); });
    });
  }).catch(() => {});
}

export function startUpdates(h) {
  hooks = h;
  serviceWorker();
  setInterval(() => { if (!document.hidden) checkVersion(); }, EVERY);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) checkVersion(); });
  addEventListener("pageshow", (e) => { if (e.persisted) checkVersion(); });
  addEventListener("online", () => checkVersion());
}

// ------------------------------------------------------------------ what's new
/** Once after an update: "Updated to x" with what changed (news.json is made from the CHANGELOG). */
export async function showNews() {
  let seen = null;
  try {
    seen = localStorage.getItem(SEEN);
    if (seen === APP_VERSION) return;
    localStorage.setItem(SEEN, APP_VERSION);
  } catch { return; }
  if (!seen && !USED_BEFORE) return;      // a first installation has nothing "new"
  let items = [];
  try {
    const news = await (await fetch(new URL(`news.json?v=${APP_VERSION}`, import.meta.url), { cache: "no-store" })).json();
    items = news[lang] || news.en || [];
  } catch { /* the title says enough */ }
  openSheet(`<h2 data-passive>${esc(t("updated_title", { v: APP_VERSION }))}</h2>
    ${items.length ? `<ul class="news">${items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : ""}
    <div class="btns"><button class="btn" type="button" data-close>${esc(t("updated_ok"))}</button></div>`);
}
