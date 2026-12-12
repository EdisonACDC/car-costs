/* The "Map" tab: charging stations, petrol stations and the prices paid before, around the car,
 * home or a place searched for. The data and even the map tiles come through Home Assistant: the
 * browser talks to nobody else (only "Take me there" opens Apple or Google Maps, when tapped).
 *
 * What is shown is chosen in the "Filters" sheet. On a tablet or PC the map fills the screen with
 * the list beside it, and the two follow each other; on a phone the list is a sheet over the map
 * (drawer.js) and a tap opens the place's sheet. */

import { mapsApp, mapsUrl, NAMES } from "./open.js?v=__VERSION__";
import * as auth from "./auth.js?v=__VERSION__";
import { LoginRequired, ApiError } from "./auth.js?v=__VERSION__";
import { t, num, symbol, shortDate, clockLabel, relativeDay, isoDay, lang } from "./i18n.js?v=__VERSION__";
import { $, $$, esc, buzz, openSheet, toast, errorText, parseNum } from "./ui.js?v=__VERSION__";
import { myPosition } from "./locate.js?v=__VERSION__";
import { searchBox, focusSearch, filterCount, isSaved, toggleSaved, takeMeUrl } from "./search.js?v=__VERSION__";
import { drawer, phone } from "./drawer.js?v=__VERSION__";
import { stationQr, openScanner, scanTarget, livePoints, liveIds } from "./qr.js?v=__VERSION__";
import { pointsHtml, wirePoints, samePoint } from "./points.js?v=__VERSION__";

let ctx; // { state, relogin, record, go }
export function initMap(c) { ctx = c; }

const RADII = [5, 10, 25];
const FUELS = ["e10", "e5", "p98", "diesel", "lpg", "cng"];
const USUAL = ["e10", "e5", "diesel"];
const TANKERKOENIG = ["tankerkoenig", "home_assistant"];
const OSM = ["openstreetmap", "openstreetmap_fuel"];   // positions everywhere, never prices
const OCM_KEYS = "https://openchargemap.org/site/profile/applications";
const CHARGERS_EVERY = 15 * 60000;
const FUEL_EVERY = 5 * 60000;
const AGAIN_AFTER = 61000;   // chargers that could not be asked: once more, by itself
// 051b5: Home Assistant answers after a few seconds with what came; the slower sources
// (Overpass) go on there and are asked for again this often, while they are still coming
const PENDING_AFTER = 2500;
const PENDING_TRIES = 24;
const SHOWN = 12;
const MINE_SHOWN = 4;
const FUEL_CREDIT = "Daten: Tankerkönig / MTS-K, CC BY 4.0";
const store = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { /* blocked */ } return null; };
const wide = () => matchMedia("(min-width:900px)").matches;

const layers = (store("car_costs_map_layers") || "chargers,fuel").split(",");
const view = {
  radius: RADII.includes(Number(store("car_costs_map_radius"))) ? Number(store("car_costs_map_radius")) : 10,
  center: "car",
  chargers: layers.includes("chargers") || !layers.includes("fuel"),
  fuel: layers.includes("fuel"),
  grade: FUELS.includes(store("car_costs_fuel")) ? store("car_costs_fuel") : "e10",
  sort: store("car_costs_map_sort") === "km" ? "km" : "price",
  free: store("car_costs_map_free") === "1",
  fit: (store("car_costs_map_fit") ?? store("car_costs_map_ac")) === "1",   // the old "AC only" filter
  priced: store("car_costs_map_priced") === "1",
  full: false,
  list: "closed",           // the list's sheet on a phone
  more: { chargers: false, fuel: false, mine: false },
};
let dest = null;          // the place searched for: {name, detail, lat, lon}, while the app is open
let data = null, dataKey = "", fetched = 0, failed = "", job = 0, busy = false, signature = "";
let followups = 0;        // asks made for the sources still coming (051b5)
let box = null, map = null, layer = null, popup = null, fitted = "";
let sheet = null;         // the list's sheet over the map (phone)
let selected = null;      // {kind, id}: the place whose bubble is open
let placing = null;       // {id, kind, name}: an entry that is being put on the map

export function setCenter(center) { view.center = center === "home" ? "home" : "car"; }
/** What is shown may be old (new entry, Home Assistant restarted): ask again the next time. */
export function staleMap() { fetched = 0; failed = ""; if (!data) dataKey = ""; }
// a QR saved (qr.js): the station's points show it at once
document.addEventListener("cc-qr-saved", () => { staleMap(); if ($("#mapview") && data) load({ quiet: true }); });

// ------------------------------------------------------------------ Leaflet
let leaflet = null;
function loadLeaflet() {
  return (leaflet ||= new Promise((resolve, reject) => {
    const css = document.createElement("link");
    css.rel = "stylesheet"; css.href = "vendor/leaflet.css?v=__VERSION__";
    document.head.prepend(css);
    const script = document.createElement("script");
    script.src = "vendor/leaflet.js?v=__VERSION__";
    script.onload = () => resolve(window.L);
    script.onerror = () => { leaflet = null; script.remove(); reject(new Error("leaflet")); };
    document.head.append(script);
  }));
}

const tiles = new Map();   // "z/x/y" -> promise of an object URL
function tileUrl(key) {
  let hit = tiles.get(key);
  if (hit) return hit;
  hit = auth.api(`/api/car_costs/tile/${key}`).then(async (res) => {
    if (!res.ok) throw new Error("tile");
    return URL.createObjectURL(await res.blob());
  });
  hit.catch(() => tiles.delete(key));
  tiles.set(key, hit);
  if (tiles.size > 300) {
    const [oldest, value] = tiles.entries().next().value;
    tiles.delete(oldest);
    value.then((u) => URL.revokeObjectURL(u), () => {});
  }
  return hit;
}

/** Tiles need the login header, so they are fetched and shown as local pictures. */
function addTiles(L, to) {
  const Tiles = L.GridLayer.extend({
    createTile(c, ready) {
      const img = document.createElement("img");
      img.alt = ""; img.setAttribute("role", "presentation");
      tileUrl(`${c.z}/${c.x}/${c.y}`).then((url) => {
        img.onload = () => ready(null, img);
        img.onerror = () => ready(new Error("tile"), img);
        img.src = url;
      }, (e) => ready(e, img));
      return img;
    },
  });
  new Tiles({ maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors, ODbL' }).addTo(to);
  to.attributionControl.setPrefix(false);
}

const pin = (L, spot, html, cls, onTap, color = "", dy = 0) => {
  const style = ` style="--dy:${Math.round(dy)}px${color ? `;--pc:${color}` : ""}"`;
  const top = /\b(car|dest|sel)\b/.test(cls) ? 2000 : /\bbest\b/.test(cls) ? 1000 : 0;
  const marker = L.marker([spot.lat, spot.lon], { icon: L.divIcon({ className: "pinwrap", html: `<span class="pin ${cls}"${style}>${html}</span>`, iconSize: [0, 0] }), zIndexOffset: top });
  if (onTap) marker.on("click", onTap);
  return marker;
};

// ---------------------------------------------------------------- mini map
let mini = null, miniBox = null, miniMarker = null;
/** The car's pin carries the time of its position. */
const carPin = (where) => `🚙${where.at ? `<i class="at">${esc(clockLabel(where.at))}</i>` : ""}`;

/** The small picture of where the car is (in the "Car" tab). */
export async function miniMap(slot, where) {
  const L = await loadLeaflet();
  if (!slot.isConnected) return;
  if (!mini) {
    miniBox = document.createElement("div");
    miniBox.className = "mapbox mini";
    slot.append(miniBox);
    mini = L.map(miniBox, { zoomControl: false, dragging: false, scrollWheelZoom: false, doubleClickZoom: false, touchZoom: false, boxZoom: false, keyboard: false });
    addTiles(L, mini);
    mini.setView([where.lat, where.lon], 15);
    miniMarker = pin(L, where, carPin(where), "car").addTo(mini);
  } else {
    slot.append(miniBox);
    miniMarker.remove();
    miniMarker = pin(L, where, carPin(where), "car").addTo(mini);
    mini.setView([where.lat, where.lon], 15, { animate: false });
  }
  mini.invalidateSize();
}

// -------------------------------------------------------------------- data
/** What the map is around, as the request says it. */
const centre = () => (view.center === "place" && dest ? `place&lat=${dest.lat}&lon=${dest.lon}` : view.center);
const key = () => `${ctx.state.entry}|${view.radius}|${centre()}`;
/** How old the data may get while the tab is open: petrol prices change faster than chargers. */
const maxAge = () => (view.fuel && data?.fuel.length ? FUEL_EVERY : CHARGERS_EVERY);
const old = () => dataKey !== key() || (!failed && !!data && Date.now() - fetched >= maxAge());

async function load({ force = false, quiet = false } = {}) {
  const mine = ++job, wanted = key();
  failed = "";
  if (dataKey !== wanted) { data = null; unselect(); }
  busy = true;
  if (!quiet || !data) draw(); else drawBar();
  try {
    const body = await auth.apiJson(`/api/car_costs/map?config_entry_id=${encodeURIComponent(ctx.state.entry)}&radius=${view.radius}&center=${centre()}${force ? "&force=1" : ""}`);
    if (mine !== job) return;
    body.mine.forEach((m, i) => { m.id ??= `m${i}`; });
    data = body; dataKey = wanted; fetched = Date.now();
    followUp(mine, quiet);
  } catch (e) {
    if (mine !== job) return;
    busy = false;
    if (e instanceof LoginRequired) return ctx.relogin();
    const text = e instanceof ApiError ? errorText(e.message) : t("unreachable");
    dataKey = wanted; fetched = Date.now();
    if (!data) failed = text;                  // what is already shown stays
    else if (force) toast(text);
  }
  busy = false;
  draw();
}

/** The sources Home Assistant is still asking: what came is shown, the rest is asked for again. */
const pendingIds = (kind) => (kind ? data?.pending?.[kind] || [] : [...(data?.pending?.chargers || []), ...(data?.pending?.fuel || [])]);
function followUp(mine, quiet) {
  if (!quiet) followups = 0;
  if (!pendingIds().length) { followups = 0; return; }
  if (followups >= PENDING_TRIES) return;   // the five-second check and AGAIN_AFTER go on
  followups += 1;
  setTimeout(() => { if (mine === job && !busy && !document.hidden && $("#mapview")) load({ quiet: true }); }, PENDING_AFTER);
}

export const mapHtml = () => `<header class="top"><div><h1>${esc(t("nav_map"))}</h1></div></header><div id="mapview"></div>`;

export function mountMap() {
  const mine = JSON.stringify([(ctx.state.ov?.entries || []).map((e) => [e.id, e.total_cost, e.station, e.latitude, e.longitude, e.place_guess, e.card]), ctx.state.ov?.cards || []]);
  if (signature && signature !== mine) staleMap();   // a new price of mine, or a changed card, shows at once
  signature = mine;
  if (!busy && old()) load({ quiet: dataKey === key() }); else draw();
}

const again = () => !!data && (missing() || loading() || !!data.stale?.chargers) && Date.now() - fetched >= AGAIN_AFTER;
matchMedia("(max-width:899px)").addEventListener("change", () => { if ($("#mapview .mapwrap")) draw(); });
setInterval(() => {
  if (!document.hidden && !busy && data && $("#mapview") && (old() || again())) load({ quiet: true });
}, 5000);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && view.full && !$("#layer .sheet")) setFull(false); });

// ------------------------------------------------------- sources and times
/** What is known about a source of prices (its name, licence and the words it asks for). */
const provider = (id) => data?.providers?.find((p) => p.id === id) || { id, name: id, attribution: id, kind: TANKERKOENIG.includes(id) ? "fuel" : "charger" };
const sourceOf = (item) => item.provider || item.source;
/** "IT · MIMIT"; a place of my own comes from my charges. */
const origin = (item) => (item.own ? t("map_own_source") : [item.country, provider(sourceOf(item)).name].filter(Boolean).join(" · "));
const chargerName = (item) => item.name || t("map_unknown_station");
const fromOsm = (item) => OSM.includes(sourceOf(item));
/** Does this country have a source of prices of this kind (the settings' table)? */
const pricedIn = (kind, country) => !!data?.coverage?.find((r) => r.country === country)?.[kind === "fuel" ? "fuel_prices" : "charger_prices"]?.length;
/** "Position from OpenStreetMap · price not available (in this country)". */
const osmNote = (kind, item) => t(pricedIn(kind, item.country) ? "map_osm_note" : "map_osm_note_country");
/** What a charger without a price says instead. */
const noPrice = (item) => item.price_text || (fromOsm(item) ? osmNote("chargers", item) : t("map_no_price"));
/** "yesterday at 08:00"; a source that only knows the day gives the day. */
export function whenLabel(iso) {
  if (!iso) return "";
  const dateOnly = /T00:00:00/.test(iso);
  const day = relativeDay(dateOnly ? iso.slice(0, 10) : isoDay(new Date(iso))).toLocaleLowerCase();
  return dateOnly ? day : t("map_at", { day, time: clockLabel(iso) });
}
/** 052b2: whole days since the prices were taken; more than OLD_DAYS is said in orange. */
const OLD_DAYS = 2;
export function daysOld(iso, now = new Date()) {
  if (!iso) return 0;
  const day = (d) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate());
  return Math.round((day(now) - day(new Date(iso))) / 86400000);
}
const isOld = (iso) => daysOld(iso) > OLD_DAYS;
const oldText = (iso) => t("map_prices_days", { n: daysOld(iso) });
const hasPrice = (kind, item) => (kind === "fuel" ? Object.values(item.prices).some((p) => p != null) : item.price != null || !!item.price_text);
/** 052: a day without a time (MIMIT) is the day of the file's extraction, said as such. */
const dayOnly = (iso) => /T00:00:00/.test(iso || "");
const extractText = (iso) => t("map_extract", { date: shortDate(iso.slice(0, 10)) });
const priceTime = (kind, item) => (!hasPrice(kind, item) || !item.price_at ? ""
  : dayOnly(item.price_at) ? extractText(item.price_at) : t("map_prices_from", { when: whenLabel(item.price_at) }));
const priceTimeHtml = (kind, item) => (hasPrice(kind, item) && item.price_at && isOld(item.price_at)
  ? `<span class="oldprice">${esc(oldText(item.price_at))}</span>` : esc(priceTime(kind, item)));
const metaLine = (kind, item) => `<div class="d meta"><span class="src">${esc(origin(item))}</span>${priceTimeHtml(kind, item)}</div>`;

/** The fuels that have a price around here; where none has, the usual three. */
function grades() {
  const found = FUELS.filter((g) => data?.fuel.some((f) => f.prices[g] != null));
  return found.length ? found : USUAL;
}
/** The chosen fuel, or the nearest one this country has; the choice itself is kept. */
function grade() {
  const list = grades();
  if (list.includes(view.grade)) return view.grade;
  return view.grade === "e10" && list.includes("e5") ? "e5" : list[0];
}
const fuelUnit = (g) => (g === "cng" ? "kg" : "L");

// ----------------------------------------------------------------- the lists
/** A price in the source's own currency: nothing is converted. */
const euro = (p, currency = "EUR") => `${num(p, 3)} ${!currency || currency === "EUR" ? "€" : currency}`;
const unit = (kind) => (kind === "refuel" ? "L" : "kWh");
const paid = (m) => t("map_paid", { price: `${num(m.price, m.kind === "refuel" ? 3 : 2)} ${symbol()}/${unit(m.kind)}`, date: shortDate(m.date) });
const mineName = (m) => m.name || t(m.kind === "refuel" ? "refuel" : "charge");
/** A charger costs what is cheapest there: the public price, one of my cards or what I paid. */
const priceOf = (kind, item) => (kind === "fuel" ? item.prices[grade()] ?? null : kind === "mine" ? item.price : item.best_price ?? item.price);
/** The card that makes a charger cheaper than anything else there, if any. */
const byCard = (item) => { const first = item.cards?.[0]; return first && first.best <= (item.best_price ?? first.best) && (item.price == null || first.best < item.price) ? first : null; };
/** What I paid there last is the cheapest known. */
const byMine = (item) => !byCard(item) && !!item.mine && item.mine.price === item.best_price && (item.price == null || item.mine.price < item.price);
const cardLine = (o) => `💳 ${o.name} (${t(o.network === "own" ? "net_own" : "net_roaming")}): ${[o.ac != null ? `AC ${euro(o.ac)}` : "", o.dc != null ? `DC ${euro(o.dc)}` : ""].filter(Boolean).join(" · ")}`;
/** The public price and each card's, the cheapest marked. */
function priceLines(item) {
  const low = item.best_price ?? item.price;
  const mark = (value, text) => `${value != null && value === low && item.cards?.length ? "✓ " : ""}${text}`;
  return [mark(item.price, priceText(item)), ...(item.cards || []).map((o) => mark(o.best, cardLine(o))), item.direct_wins ? t("map_direct_wins") : ""].filter(Boolean);
}
const byPrice = (kind) => (a, b) => (priceOf(kind, a) ?? 99) - (priceOf(kind, b) ?? 99) || (a.km ?? 999) - (b.km ?? 999);
const byDistance = (kind) => (a, b) => (a.km ?? 999) - (b.km ?? 999) || (priceOf(kind, a) ?? 99) - (priceOf(kind, b) ?? 99);
function cheapest(kind, list) {
  const priced = list.filter((i) => priceOf(kind, i) != null && i.open !== false);
  return priced.length ? priced.sort(byPrice(kind))[0].id : null;
}
/** The places of one kind that pass the filters, in the chosen order. */
function listed(kind) {
  let list = data[kind];
  if (kind === "chargers") list = list.filter((c) => (!view.free || c.free > 0) && (!view.fit || c.fit === true) && (!view.priced || priceOf(kind, c) != null));
  return [...list].sort((view.sort === "km" ? byDistance : byPrice)(kind));
}
/** Green for the cheapest of what is shown, red for the dearest. */
function colours(kind, list) {
  const prices = list.map((i) => priceOf(kind, i)).filter((p) => p != null);
  const low = Math.min(...prices), high = Math.max(...prices);
  return (price) => (price == null ? "" : `hsl(${Math.round(128 * (1 - (high > low ? (price - low) / (high - low) : 0)))} 74% 31%)`);
}

function power(c) {
  return [c.dc_kw ? `DC ${num(c.dc_kw, 0)} kW` : "", c.ac_kw ? `AC ${num(c.ac_kw, 0)} kW` : ""].filter(Boolean).join(" · ");
}
const availability = (c) => (c.total == null ? "" : c.free == null ? t("map_unknown_free", { n: c.total }) : t("map_free", { free: c.free, n: c.total }));
const priceText = (c) => (c.price != null ? `${euro(c.price, c.currency)}/kWh${c.extra_fees ? " +" : ""}` : noPrice(c));
const shownPrice = (kind, item) => {
  const price = priceOf(kind, item);
  if (kind === "fuel") return price != null ? euro(price, item.currency) : "–";
  if (kind === "chargers" && byCard(item)) return `${euro(price)} 💳`;
  if (kind === "chargers" && byMine(item)) return `${euro(price)} 💶`;
  return price != null ? `${euro(price, item.currency)}${item.extra_fees ? " +" : ""}` : "";
};
const subline = (kind, item) => [item.km != null ? `${num(item.km, 1)} km` : "",
  kind === "fuel" ? (item.open === false ? t("map_closed") : item.address) : [power(item), availability(item)].filter(Boolean).join(" · ")].filter(Boolean).join(" · ");

const isSelected = (kind, id) => selected?.kind === kind && selected.id === id;
const titleOf = (kind, item) => (kind === "mine" ? mineName(item) : kind === "chargers" ? chargerName(item) : item.name);
/** A place of the map as a favourite keeps it. */
const asPlace = (kind, item) => ({ name: titleOf(kind, item), detail: item.address || "", lat: item.lat, lon: item.lon });
const saveLabel = (p) => (isSaved(p) ? `⭐ ${t("map_unsave")}` : `☆ ${t("map_save")}`);

function row(kind, item, best, peek = false) {
  const fuel = kind === "fuel";
  const unpriced = !fuel && priceOf(kind, item) == null;
  const card = !fuel && byCard(item);
  // without a public price, what I paid there is its price
  const note = [fuel ? (fromOsm(item) && !hasPrice("fuel", item) ? osmNote("fuel", item) : "")
    : unpriced ? noPrice(item)
      : card ? [card.name, item.price != null ? t("map_public", { price: euro(item.price) }) : ""].filter(Boolean).join(" · ")
        : !item.own && item.price == null ? noPrice(item) : "",
  item.customers ? t("map_customers") : "",
  !fuel && item.direct_wins ? t("map_direct_wins") : ""].filter(Boolean).join(" · ");
  const mine = !fuel && item.mine ? paid(item.mine) : "";
  const ids = peek ? `data-peek="${esc(item.id)}"` : `data-place="${esc(item.id)}"`;
  return `<button class="row place ${item.id === best ? "best" : ""} ${isSelected(kind, item.id) ? "sel" : ""}" ${ids} data-kind="${kind}"><div class="badge">${fuel ? "⛽" : item.free === 0 ? "⛔" : "🔌"}</div>
    <div class="m"><div class="t">${isSaved(item) ? "⭐ " : ""}${esc(titleOf(kind, item))}</div><div class="d">${esc(subline(kind, item))}</div>${!peek && (note || mine) ? `<div class="d">${esc([note, mine].filter(Boolean).join(" · "))}</div>` : ""}${peek ? "" : metaLine(kind, item)}</div>
    <div class="p">${esc(shownPrice(kind, item))}${item.id === best ? `<small>${esc(t("map_cheapest"))}</small>` : ""}</div></button>`;
}

function section(kind, title) {
  const sorted = listed(kind);
  const best = cheapest(kind, sorted);
  const shown = view.more[kind] ? sorted : sorted.slice(0, SHOWN);
  return `<div class="sec"><h2>${esc(title)}</h2>${sorted.length > SHOWN ? `<button data-more="${kind}">${esc(view.more[kind] ? t("map_less") : t("map_more", { n: sorted.length }))}</button>` : ""}</div>
    <section class="list glass" id="list-${kind}">${shown.length ? shown.map((i) => row(kind, i, best)).join("") : `<div class="empty">${esc(t(emptyText(kind)))}</div>`}</section>`;
}

/** The chargers could not be asked: nothing is known, which is not "none here". */
const missing = () => !!data?.errors.some((e) => e === "chargers_failed" || e === "osm_unavailable" || e === "osm_fuel_unavailable");
const loading = () => !!data?.errors.some((e) => e.endsWith("_loading"));

/** Why a list is empty: it says so instead of just being empty. */
function emptyText(kind) {
  if (data[kind].length) return "map_filtered";
  const has = (e) => data.errors.includes(e);
  if (has(`${kind}_loading`) || pendingIds(kind).length) return "map_loading_source";
  if (has(`${kind}_failed`)) return "map_again";
  // 051b3: OpenStreetMap neither from GitHub nor from Overpass: the note says it, the list
  // says it is asked again in a minute
  if (has(kind === "chargers" ? "osm_unavailable" : "osm_fuel_unavailable")) return "map_again";
  if (kind === "fuel" && (has("no_fuel_country") || has("no_fuel_source"))) return "map_no_fuel_here";
  if (kind === "chargers" && has("chargers_need_key")) return "map_no_chargers_here";
  return "map_none";
}

const fuelPriced = () => view.fuel && !!data?.fuel.some((f) => TANKERKOENIG.includes(sourceOf(f)) && hasPrice("fuel", f));

/** The sources behind what is shown, in the order they were asked. */
const shownSources = () => (data?.sources || []).map(provider).filter((p) => (p.kind === "fuel" ? view.fuel : view.chargers));

function problem(error) {
  const kind = error.startsWith("chargers") ? "charger" : "fuel";
  const names = error.endsWith("_failed") ? (data.providers || []).filter((p) => p.kind === kind && p.state === "error").map((p) => p.name) : [];
  return `${t(`map_${error}`)}${names.length ? ` (${names.join(", ")})` : ""}`;
}

/** Every source asks to be named; some also want a link to them. */
function credits() {
  const seen = new Map();
  for (const p of shownSources()) if (!TANKERKOENIG.includes(p.id)) seen.set(p.attribution, p.url);
  return [...seen].map(([text, url]) => (url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>` : esc(text))).join(" · ");
}

/** "My prices": what I paid away from home, also where the place is not known yet. */
function mineSection() {
  const all = data.mine;
  if (!all.length) return "";
  const write = ctx.state.perm === "edit";
  const shown = view.more.mine ? all : all.slice(0, MINE_SHOWN);
  const line = (m) => {
    const warn = m.lat == null ? t("map_unplaced") : m.guess ? t("place_ask") : "";
    return `<div class="mineitem"><button class="row ${isSelected("mine", m.id) ? "sel" : ""}" data-mine="${esc(m.id)}"><div class="badge">${m.kind === "refuel" ? "⛽" : "💶"}</div>
      <div class="m"><div class="t">${esc(mineName(m))}</div><div class="d">${esc([m.km != null ? `${num(m.km, 1)} km` : "", paid(m)].filter(Boolean).join(" · "))}</div>${warn ? `<div class="d warnline">${esc(warn)}</div>` : ""}</div></button>
      ${write && m.lat == null ? `<button class="chip put" data-put="${esc(m.id)}">📍 ${esc(t("map_put"))}</button>` : ""}</div>`;
  };
  return `<div class="sec"><h2>${esc(t("map_mine"))}</h2>${all.length > MINE_SHOWN ? `<button data-more="mine">${esc(view.more.mine ? t("map_less") : t("map_more", { n: all.length }))}</button>` : ""}</div>
    <section class="list glass" id="list-mine">${shown.map(line).join("")}</section>`;
}

function lists() {
  if (failed) return `<div class="empty">${esc(failed)}<div class="btns"><button class="btn ghost" data-again>${esc(t("retry"))}</button></div></div>`;
  if (!data) return `<div class="empty"><div class="spin"></div>${esc(t("loading"))}</div>`;
  const stale = data.stale?.chargers, staleFuel = data.stale?.fuel;
  const unpriced = view.chargers && data.chargers.length > 0 && data.chargers.every((c) => !hasPrice("chargers", c) && c.best_price == null);
  const notes = [...new Set(data.errors)].map((e) => (e === "ocm_bad_key"
    ? `<div class="note warn" id="map-ocm-key">${esc(t("map_ocm_bad_key"))} <a href="${OCM_KEYS}" target="_blank" rel="noopener">${esc(t("map_ocm_new_key"))} ↗</a></div>`
    : `<div class="note warn">${esc(problem(e))}</div>`)).join("")
    + (view.chargers && stale ? `<div class="note warn" id="map-stale">${esc(t("map_stale", { time: clockLabel(stale) }))}</div>` : "")
    + (view.fuel && staleFuel ? `<div class="note warn" id="map-stale-fuel">${esc(t("map_stale_fuel", { when: whenLabel(staleFuel) }))}</div>` : "")
    + (unpriced ? `<div class="note" id="map-unpriced">${esc(t("map_chargers_unpriced"))}</div>` : "");
  const mine = mineSection();
  const others = credits();
  const places = `${view.chargers ? section("chargers", t("map_chargers")) : ""}${view.fuel ? section("fuel", t("map_fuel")) : ""}`;
  // on a phone the half open list is for the places around; my prices follow them
  return `${notes}${phone() ? places + mine : mine + places}
    <div class="footnote">${esc(t("map_legend"))}</div>
    ${others ? `<div class="footnote" id="source-credits">${esc(t("map_data"))} ${others}</div>` : ""}
    ${fuelPriced() ? `<div class="footnote" id="fuel-credit">${esc(FUEL_CREDIT)}</div>` : ""}`;
}

// ------------------------------------------------------------------- drawing
/** Where the map is around, as chosen: without a car's position, home. */
const around = () => (view.center === "place" && dest ? "place" : view.center === "home" || (data && !data.car) ? "home" : "car");
const AROUND = { car: ["🚙", "map_center_car"], home: ["🏠", "place_home"], place: ["📍", "map_center_place"] };
const gradeShort = () => (grade() === "e10" ? "E10" : t(`grade_${grade()}`));

/** One thin line that says what is shown; a tap opens the filters. */
function summary() {
  const [icon, name] = AROUND[around()];
  const shown = [view.chargers ? "⚡" : "", view.fuel ? `⛽ ${gradeShort()}` : ""].filter(Boolean).join(" + ");
  const only = view.chargers ? [view.priced && t("map_only_priced"), view.free && t("map_only_free"), view.fit && t("map_only_fit")].filter(Boolean) : [];
  const pills = [around() === "place" ? icon : `${icon} ${t(name)}`, `${view.radius} km`, shown, t(view.sort === "km" ? "pill_km" : "pill_price"), ...only];
  return `<button type="button" class="pills" data-filters aria-label="${esc(`${t("filters")}: ${pills.join(", ")}`)}">${pills.map((p) => `<span>${esc(p)}</span>`).join("")}</button>`;
}
const DEFAULTS = { radius: 10, chargers: true, fuel: true, grade: "e10", sort: "price", free: false, fit: false, priced: false };
/** How many choices differ from the usual ones (the fuel one drives is no filter). */
const changedFilters = () => Object.keys(DEFAULTS).filter((k) => k !== "grade" && view[k] !== DEFAULTS[k]).length;

/** The car, home and the place searched for: round buttons on the map. */
function centres() {
  const at = around();
  const button = (value) => { const [icon, name] = AROUND[value]; return `<button type="button" class="mapbtn ${at === value ? "on" : ""}" data-center="${value}" aria-pressed="${at === value}" aria-label="${esc(t(name))}" title="${esc(t(name))}">${icon}</button>`; };
  return `${data && !data.car ? "" : button("car")}${button("home")}${button("place")}`;
}

/** Everything that is chosen: in a sheet, taken over with "Apply" and kept on this device. */
function openFilters() {
  buzz(5);
  const draft = Object.fromEntries(Object.keys(DEFAULTS).map((k) => [k, view[k]]));
  draft.grade = grade();
  const found = grades();
  const choice = (attr, value, on, label) => `<button type="button" class="${on ? "on" : ""}" data-${attr}="${value}" aria-pressed="${on}">${esc(label)}</button>`;
  const group = (id, title, columns, buttons) => `<div class="fgroup" id="f-${id}"><div class="lbl">${esc(title)}</div><div class="fseg" style="--n:${columns}">${buttons.join("")}</div></div>`;
  const body = () => [
    group("radius", t("filter_radius"), 3, RADII.map((r) => choice("rad", r, draft.radius === r, `${r} km`))),
    group("show", t("filter_show"), 2, [choice("show", "chargers", draft.chargers, `🔌 ${t("map_chargers")}`), choice("show", "fuel", draft.fuel, `⛽ ${t("map_fuel")}`)]),
    draft.fuel ? group("fuel", t("filter_fuel"), Math.min(3, found.length), found.map((f) => choice("fuel", f, draft.grade === f, t(`grade_${f}`)))) : "",
    draft.chargers ? group("only", t("map_chargers"), 2, [choice("only", "all", !draft.priced && !draft.free && !draft.fit, t("map_all")), choice("only", "priced", draft.priced, t("map_only_priced")),
      choice("only", "free", draft.free, t("map_only_free")), choice("only", "fit", draft.fit, t("map_only_fit"))]) : "",
    group("order", t("filter_sort"), 2, [choice("order", "price", draft.sort === "price", t("map_sort_price")), choice("order", "km", draft.sort === "km", t("map_distance"))]),
  ].join("");
  const panel = openSheet(`<h2>${esc(t("filters"))}</h2><div id="fbody">${body()}</div>
    <div class="btns two fbtns"><button type="button" class="btn ghost" id="f-reset">${esc(t("filter_reset"))}</button><button type="button" class="btn" id="f-apply">${esc(t("filter_apply"))}</button></div>`);
  panel.el.classList.add("filtersheet");
  const again = () => { $("#fbody", panel.el).innerHTML = body(); };
  $("#fbody", panel.el).onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const d = b.dataset;
    if (d.rad) draft.radius = Number(d.rad);
    if (d.show) { draft[d.show] = !draft[d.show]; if (!draft.chargers && !draft.fuel) draft[d.show === "fuel" ? "chargers" : "fuel"] = true; }
    if (d.fuel) draft.grade = d.fuel;
    if (d.only === "all") draft.priced = draft.free = draft.fit = false;
    else if (d.only) draft[d.only] = !draft[d.only];
    if (d.order) draft.sort = d.order;
    buzz(4);
    again();
  };
  $("#f-reset", panel.el).onclick = () => { Object.assign(draft, DEFAULTS); if (!found.includes(draft.grade)) draft.grade = found[0]; buzz(4); again(); };
  const shown = grade();
  $("#f-apply", panel.el).onclick = () => { panel.close(); applyFilters(draft, draft.grade !== shown); };
}

function applyFilters(chosen, fuelChosen) {
  // a stand-in fuel of this country (E10 not sold here) does not replace the one chosen before
  Object.assign(view, chosen, fuelChosen ? {} : { grade: view.grade });
  store("car_costs_map_radius", String(view.radius));
  store("car_costs_map_layers", ["chargers", "fuel"].filter((k) => view[k]).join(","));
  store("car_costs_fuel", view.grade);
  store("car_costs_map_sort", view.sort);
  for (const k of ["free", "fit", "priced"]) store(`car_costs_map_${k}`, view[k] ? "1" : "0");
  view.more = { chargers: false, fuel: false, mine: false };
  unselect();
  buzz(8);
  if (old()) load(); else draw();
}

/** Which place the distances are from, to keep it or to drive there. */
function destLine() {
  return `<div class="m"><div class="t">📍 ${esc(dest.name)}</div><div class="d">${esc([dest.detail, t("map_from_place")].filter(Boolean).join(" · "))}</div></div>
    <button type="button" class="mapchip" data-star aria-pressed="${isSaved(dest)}" aria-label="${esc(t(isSaved(dest) ? "map_unsave" : "map_save"))}" title="${esc(t(isSaved(dest) ? "map_unsave" : "map_save"))}">${isSaved(dest) ? "⭐" : "☆"}</button>
    <a class="mapchip" id="dest-go" target="_blank" rel="noopener" href="${takeMeUrl(dest)}" aria-label="${esc(t("map_take_me"))}" title="${esc(t("map_take_me"))}">🧭<span> ${esc(t("map_take_me"))}</span></a>`;
}
/** What lies on top of the page and of the map. */
function drawAround() {
  const el = $("#mapview");
  $("#mapcontrols", el).innerHTML = summary();
  const pills = $(".pills", el);
  pills.classList.toggle("more", pills.scrollWidth > pills.clientWidth + 1);
  $("#centres", el).innerHTML = centres();
  const line = $("#destline", el), shown = around() === "place";
  line.hidden = !shown;
  line.innerHTML = shown ? destLine() : "";
  filterCount(changedFilters());
}

/** The closed sheet shows one place: the cheapest charger, else the cheapest pump. */
function peek() {
  if (failed) return `<div class="peekline">${esc(failed)}</div>`;
  if (!data) return `<div class="peekline"><div class="spin small"></div>${esc(t("loading"))}</div>`;
  const kinds = ["chargers", "fuel"].filter((k) => view[k]);
  for (const kind of kinds) {
    const list = listed(kind), best = cheapest(kind, list);
    if (best != null) return row(kind, list.find((i) => i.id === best), best, true);
  }
  const kind = kinds.find((k) => listed(k).length);
  return kind ? row(kind, listed(kind)[0], null, true) : `<div class="peekline">${esc(t(emptyText(kinds[0])))}</div>`;
}
function drawList() {
  const list = $("#maplist");
  if (!list) return;
  const top = list.scrollTop;
  list.innerHTML = lists();
  list.scrollTop = top;
  $("#listpeek").innerHTML = peek();
}

/** A place was searched for: the map goes there. */
function goTo(place) {
  dest = place;
  view.center = "place";
  view.more = { chargers: false, fuel: false, mine: false };
  unselect();
  buzz(4);
  if (old()) load(); else draw();
}
/** The favourites changed: the stars in the list and by the destination follow. */
function starred() {
  if (!$("#mapview .mapwrap") || !data) return;
  drawAround();
  drawList();
  mark();
}

/** "Prices updated at 14:05 · MobiData BW", with the button that asks again. */
function bar() {
  if (!data) return "";
  const times = ["chargers", "fuel"].filter((k) => view[k]).map((k) => data.updated?.[k]).filter(Boolean).sort();
  const names = [...new Set(shownSources().map((p) => p.name))];   // OpenStreetMap gives both kinds
  const today = times.length && isoDay(new Date(times[0])) === isoDay(new Date());
  const old = times.length && isOld(times[0]);   // 052b2: older than two days, in orange
  const since = !times.length || old ? "" : dayOnly(times[0]) ? extractText(times[0]) : today ? t("map_updated", { time: clockLabel(times[0]) }) : t("map_updated_on", { when: whenLabel(times[0]) });
  const text = [since, ...names].filter(Boolean).join(" · ");
  const oldHtml = old ? `<span class="oldprice" title="${esc(dayOnly(times[0]) ? extractText(times[0]) : t("map_updated_on", { when: whenLabel(times[0]) }))}">${esc(oldText(times[0]))}</span>${names.length ? " · " : ""}` : "";
  const coming = [...new Set(["chargers", "fuel"].filter((k) => view[k]).flatMap(pendingIds).map((id) => provider(id).name))];
  const more = coming.length ? `<span class="coming" id="map-coming"><span class="spin small"></span>${esc(t("map_coming", { names: coming.join(", ") }))}</span>` : "";
  return `<div class="pricebar"><span id="map-updated">${oldHtml}${esc(text)}</span>${more}<button class="chip ${busy ? "turning" : ""}" data-refresh aria-label="${esc(t("map_refresh"))}" title="${esc(t("map_refresh"))}" ${busy ? "disabled" : ""}><span>↻</span></button></div>`;
}
function drawBar() { const el = $("#mapbar"); if (el) el.innerHTML = bar(); }

function draw() {
  const el = $("#mapview");
  if (!el) return;
  if (!$(".mapwrap", el)) {
    view.full = false;
    el.innerHTML = `<div id="mapcontrols"></div><div class="mapwrap"><div id="mapslot" class="glass"><button type="button" class="fsbtn" data-full></button><div id="centres"></div><div id="destline" class="destline" hidden></div><div id="placebar" hidden></div></div>
      <div class="mapside glass"><div class="listhead"><button type="button" class="grip" data-grip aria-label="${esc(t("list_grip"))}"><i></i></button><div id="listpeek"></div><div id="mapbar"></div></div><div id="maplist"></div></div></div>`;
    el.prepend(searchBox({ go: goTo, changed: starred, filters: openFilters, relogin: () => ctx.relogin() }));
    el.onclick = tap;
    sheet = drawer($(".mapside", el), { state: view.list, changed: (state) => { view.list = state; } });
  }
  drawAround();
  drawBar();
  drawList();
  drawFull();
  drawPlacing();
  sheet.apply();
  showMap($("#mapslot", el));
}

function drawFull() {
  const slot = $("#mapslot"), b = $(".fsbtn", slot || document);
  if (!slot || !b) return;
  slot.classList.toggle("full", view.full);
  b.textContent = view.full ? "✕" : "⛶";
  b.setAttribute("aria-label", t(view.full ? "close" : "map_fullscreen"));
  b.title = t(view.full ? "close" : "map_fullscreen");
}
function setFull(on) {
  view.full = on;
  drawFull();
  map?.invalidateSize();
}

async function showMap(slot) {
  let L;
  try { L = await loadLeaflet(); } catch { slot.remove(); return; }
  if (!slot.isConnected) return;
  if (!map) {
    box = document.createElement("div");
    box.className = "mapbox";
    slot.prepend(box);
    map = L.map(box, { zoomControl: !phone() });
    addTiles(L, map);
    map.setView([51, 10], 6);
    layer = L.layerGroup().addTo(map);
    popup = L.popup({ offset: [0, -14], autoPanPadding: [24, 24], maxWidth: 320 });
    map.on("zoomend", () => markers(L));
    map.on("popupclose", (e) => { if (e.popup === popup) { selected = null; mark(); markers(L); } });
    map.on("click", (e) => { if (placing) put(e.latlng.lat, e.latlng.lng); });
    new ResizeObserver(() => { if (box.isConnected && box.clientHeight) map.invalidateSize(); }).observe(box);
  } else if (box.parentElement !== slot) slot.prepend(box);
  map.invalidateSize();
  if (data && fitted !== dataKey) {
    fitted = dataKey;
    const under = phone() ? parseFloat(slot.parentElement.style.getPropertyValue("--under")) || 0 : 0;
    map.fitBounds(L.latLng(data.center.lat, data.center.lon).toBounds(data.radius * 2000), { animate: false, paddingBottomRight: [0, Math.min(under, map.getSize().y / 3)] });
  }
  markers(L);
}

/** Everything on the map as {kind, item, price}; paid places that no shown charger stands for too. */
function points() {
  const out = [];
  const kinds = ["chargers", "fuel"].filter((k) => view[k]);
  for (const kind of kinds) {
    const list = listed(kind), colour = colours(kind, list), best = cheapest(kind, list);
    for (const item of list) if (item.lat != null) out.push({ kind, item, lat: item.lat, lon: item.lon, best: item.id === best, price: priceOf(kind, item), colour: colour(priceOf(kind, item)) });
  }
  const covered = (m) => out.some((p) => p.kind === "chargers" && p.item.mine && Math.abs(p.lat - m.lat) < 0.001 && Math.abs(p.lon - m.lon) < 0.001);
  for (const m of data.mine) if (m.lat != null && !covered(m)) out.push({ kind: "mine", item: m, lat: m.lat, lon: m.lon, best: false, price: m.price, colour: "" });
  return out;
}

function label(p) {
  if (p.kind === "mine") return `💶 ${num(p.price, 2)} · ${shortDate(p.item.date)}`;
  const icon = p.kind === "fuel" ? "⛽" : p.item.free === 0 ? "⛔" : "⚡";
  if (p.kind === "chargers" && byMine(p.item)) return `${icon} 💶 ${num(p.price, 2)} · ${shortDate(p.item.mine.date)}`;
  const mine = p.kind === "chargers" && p.item.mine ? ` · 💶 ${num(p.item.mine.price, 2)} · ${shortDate(p.item.mine.date)}` : "";
  const card = p.kind === "chargers" && byCard(p.item) ? " 💳" : "";
  return `${icon}${p.price != null ? ` ${num(p.price, 2)}${card}` : ""}${mine}`;
}

function onePin(L, p, dy = 0) {
  const cls = [p.kind === "fuel" ? "fuel" : p.kind === "mine" ? "mine" : "ch", p.colour ? "priced" : "", p.best ? "best" : "",
    p.kind === "chargers" && p.item.free === 0 ? "busy" : "", p.item.open === false ? "closed" : "",
    p.kind === "chargers" && p.item.mine ? "mine" : "", isSelected(p.kind, p.item.id) ? "sel" : ""].filter(Boolean).join(" ");
  pin(L, p, esc(label(p)), cls, () => choose(p.kind, p.item.id, "map"), p.colour, dy).addTo(layer);
}

/** What a group says besides its number: from which price ("21 · from 0,34 €"). */
function groupText(items) {
  const priced = items.filter((p) => p.kind !== "mine" && p.price != null);
  const chargers = priced.filter((p) => p.kind === "chargers");
  const low = (chargers.length ? chargers : priced).reduce((a, p) => (a && a.price <= p.price ? a : p), null);
  const currency = low?.item.currency;
  return {
    low,
    extra: items.some((p) => p.kind === "mine" || p.item.mine) ? "💶" : "",
    from: low ? `· ${t("map_from", { price: `${num(low.price, 2)} ${!currency || currency === "EUR" ? "€" : currency}` })}` : "",
  };
}

function cluster(L, group) {
  const { low, extra, from } = groupText(group.items);
  const cls = ["cluster", low?.colour ? "priced" : "", group.items.some((p) => p.best) ? "best" : ""].filter(Boolean).join(" ");
  const html = `<b>${group.items.length}</b>${extra ? `<i>${extra}</i>` : ""}${from ? `<span>${esc(from)}</span>` : ""}`;
  pin(L, group.items[0], html, cls, () => openCluster(L, group.items), low?.colour || "", group.dy).addTo(layer);
}

const meter = document.createElement("canvas").getContext("2d");
function textWidth(text, size) {
  meter.font = `650 ${size}px ${getComputedStyle(box).fontFamily}`;
  return meter.measureText(text).width;
}
/** Do two labels (their middle points and sizes) cover each other? */
const covers = (a, b) => Math.abs(a.x - b.x) < (a.w + b.w) / 2 + 2 && Math.abs(a.y + a.dy - b.y - b.dy) < (a.h + b.h) / 2 + 2;

/** Pins into groups so that no label covers another: a price near a group goes into it, and the
 *  group grows with its text until nothing touches. A group stands where its first (best) place is.
 *  A label that would sit on the car, home or the destination steps above or below it. */
function grouped(order, zoom, own) {
  const small = phone() ? 15 : 12;
  const make = (items, rank) => {
    const at = map.project([items[0].lat, items[0].lon], zoom);
    let w, h;
    if (items.length === 1) {
      const size = items[0].best ? small + 1.5 : small;
      w = textWidth(label(items[0]), size) + 24; h = size + 17;
    } else {
      const { extra, from } = groupText(items);
      w = Math.max(38, textWidth([items.length, extra, from].filter(Boolean).join(" "), small + 1) + 28); h = phone() ? 40 : 38;
    }
    const g = { items, rank, x: at.x, y: at.y, w, h, dy: 0 };
    // away from the car, home or destination it covers, and on in the same direction past the others
    let on = own.find((o) => covers(g, o)), way = 0;
    for (let i = 0; on && i < own.length * 2; i++, on = own.find((o) => covers(g, o))) {
      way ||= g.y <= on.y + on.dy ? -1 : 1;
      g.dy = on.y + on.dy + way * ((on.h + h) / 2 + 3) - g.y;
    }
    return g;
  };
  const groups = [];
  order.forEach((p, i) => {
    let g = make([p], i), other;
    while ((other = groups.find((o) => covers(o, g)))) {
      groups.splice(groups.indexOf(other), 1);
      const [first, second] = other.rank < g.rank ? [other, g] : [g, other];
      g = make([...first.items, ...second.items], first.rank);
    }
    groups.push(g);
  });
  return groups;
}

/** Pins that would cover each other become one with their number; closer in, they separate. */
function markers(L) {
  if (!layer) return;
  layer.clearLayers();
  credit();
  if (!data) return;
  const c = data.center;
  L.circle([c.lat, c.lon], { radius: data.radius * 1000, color: "#1f9d6b", weight: 1, fill: false, interactive: false }).addTo(layer);
  pin(L, data.home, "🏠", "home").addTo(layer);
  if (data.car) pin(L, data.car, carPin(data.car), "car").addTo(layer);
  const looked = c.kind === "place" ? c : null;
  if (looked) pin(L, looked, `📍 ${esc(t("map_center_place"))}`, "dest").addTo(layer);
  const zoom = map.getZoom();
  const all = points();
  const chosen = all.find((p) => isSelected(p.kind, p.item.id));
  const order = all.filter((p) => p !== chosen).sort((a, b) => Number(b.best) - Number(a.best) || (a.price ?? 99) - (b.price ?? 99));
  const fixed = (spot, w, h, dy = 0) => { const at = map.project([spot.lat, spot.lon], zoom); return { x: at.x, y: at.y, w, h, dy }; };
  const own = [fixed(data.home, 40, 36), data.car && fixed(data.car, 46, data.car.at ? 58 : 36, data.car.at ? 11 : 0),
    looked && fixed(looked, textWidth(`📍 ${t("map_center_place")}`, 13) + 28, 32)].filter(Boolean);
  for (const g of grouped(order, zoom, own)) if (g.items.length > 1) cluster(L, g); else onePin(L, g.items[0], g.dy);
  if (chosen) onePin(L, chosen);
  box.dataset.zoom = String(zoom);
}

let credited = new Set();
function credit() {
  // OpenStreetMap is named by the tiles already
  const wanted = new Set(shownSources().filter((p) => !TANKERKOENIG.includes(p.id) && !OSM.includes(p.id)).map((p) => esc(p.attribution)));
  if (fuelPriced()) wanted.add(FUEL_CREDIT);
  for (const text of credited) if (!wanted.has(text)) map.attributionControl.removeAttribution(text);
  for (const text of wanted) if (!credited.has(text)) map.attributionControl.addAttribution(text);
  credited = wanted;
}

function openCluster(L, items) {
  const bounds = L.latLngBounds(items.map((p) => [p.lat, p.lon]));
  const together = bounds.getNorthEast().distanceTo(bounds.getSouthWest()) < 25;
  if (!together && map.getZoom() < 18) {
    // always closer than now, also when the group is wider on the screen than on the ground
    const fits = map.getBoundsZoom(bounds, false, window.L.point(120, 120));
    map.setView(bounds.getCenter(), Math.min(18, Math.max(fits, map.getZoom() + 1)), { animate: false });
    return;
  }
  // at the same place: no zoom separates them, so they are listed
  const node = document.createElement("div");
  node.className = "pop";
  for (const p of items) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "popline";
    b.textContent = `${titleOf(p.kind, p.item)} ${p.price != null ? `· ${euro(p.price)}` : ""}`;
    b.onclick = () => { map.closePopup(); choose(p.kind, p.item.id, "map"); };
    node.append(b);
  }
  selected = null;
  popup.setLatLng([items[0].lat, items[0].lon]).setContent(node).openOn(map);
}

// --------------------------------------------------------- list ↔ map
const find = (kind, id) => (kind === "mine" ? data.mine : data[kind]).find((i) => i.id === id);

function mark() {
  $$("#maplist .row").forEach((r) => r.classList.toggle("sel", selected != null && (r.dataset.place === selected.id && r.dataset.kind === selected.kind || selected.kind === "mine" && r.dataset.mine === selected.id)));
}
function unselect() { selected = null; if (popup && map) map.closePopup(popup); }

/** A place was tapped, in the list or on the map. On a wide screen the other side follows. */
function choose(kind, id, from) {
  const item = data && find(kind, id);
  if (!item) return;
  if (placing) {            // a known place chosen in the list or on the map is where it was
    if (kind !== "mine" && item.lat != null) put(item.lat, item.lon);
    return;
  }
  if (!wide() || item.lat == null || !map) return details(kind, item);
  buzz(4);
  if (from === "list") map.setView([item.lat, item.lon], Math.max(map.getZoom(), 16), { animate: false });
  selected = { kind, id };
  const node = document.createElement("div");
  node.className = "pop";
  const info = kind === "mine" ? paid(item) : [...(kind === "fuel" ? [item.prices[grade()] != null ? `${euro(item.prices[grade()], item.currency)}/${fuelUnit(grade())}` : ""]
    : [...priceLines(item), item.mine ? paid(item.mine) : ""]), subline(kind, item), origin(item), priceTime(kind, item)].filter(Boolean).join("\n");
  const there = item.lat != null ? asPlace(kind, item) : null;
  const qr = kind === "chargers" ? stationQr(item).pay : "";
  const at = kind === "chargers" ? pointsHtml(item, { compact: true, write: ctx.state.perm === "edit" }) : "";
  node.innerHTML = `<b>${esc(titleOf(kind, item))}</b><p>${esc(info)}</p>${qr}${at}${there ? `<a class="btn" data-go target="_blank" rel="noopener" href="${takeMeUrl(there)}">🧭 ${esc(t("map_take_me"))}</a>` : ""}
    <div class="popbtns">${there && kind !== "mine" ? `<button type="button" class="popline" data-keep>${esc(saveLabel(there))}</button>` : ""}<button type="button" class="popline" data-open>${esc(t("map_details"))}</button></div>`;
  $("[data-open]", node).onclick = () => details(kind, item);
  wirePoints(node, item, unselect);
  const keeping = $("[data-keep]", node);
  if (keeping) keeping.onclick = () => { buzz(8); toggleSaved(there); keeping.textContent = saveLabel(there); starred(); };
  popup.setLatLng([item.lat, item.lon]).setContent(node).openOn(map);
  markers(window.L);
  if (from === "map" && kind !== "mine") {
    const position = listed(kind).findIndex((i) => i.id === id);
    if (position >= SHOWN && !view.more[kind]) { view.more[kind] = true; drawList(); }
  }
  mark();
  if (from === "map") {
    const list = $("#maplist"), chosen = $("#maplist .row.sel");
    if (list && chosen) list.scrollTop += chosen.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight / 3;
  }
}

function tap(e) {
  const b = e.target.closest("button");
  if (!b || b.closest(".leaflet-container")) return;
  const d = b.dataset;
  if (b.closest("#mapsearch")) return;            // the search box looks after itself
  if (d.full !== undefined) return setFull(!view.full);
  if (d.star !== undefined) { buzz(8); toggleSaved(dest); return starred(); }
  if (d.cancel !== undefined) { placing = null; return draw(); }
  if (d.here !== undefined) return here(b);
  if (d.put !== undefined) { const m = find("mine", d.put); return m && putOnMap(m); }
  if (d.again !== undefined) return load();
  if (d.refresh !== undefined) { buzz(8); return load({ force: true, quiet: true }); }
  if (d.filters !== undefined) return openFilters();
  if (d.center === "place" && !dest) return focusSearch();
  if (d.center) { view.center = d.center; buzz(4); return load(); }
  if (d.more) { view.more[d.more] = !view.more[d.more]; return draw(); }
  if (d.mine !== undefined) return choose("mine", d.mine, "list");
  if (d.peek !== undefined) return choose(d.kind, data[d.kind].find((i) => String(i.id) === d.peek)?.id, "list");
  if (d.place) return choose(d.kind, d.place, "list");
}

// ------------------------------------------------------------- one place
const stationName = (item) => [item.name, item.address].filter(Boolean).join(" · ").slice(0, 80);

function pointSheet(title, rows, spot, entry, extra = null) {
  const lit = () => sheet.el.querySelector(".prow.hl")?.scrollIntoView({ block: "center" });
  buzz(5);
  const app = mapsApp();   // 0.5 rc 4: the maps app chosen on this phone, else both
  const go = spot?.lat == null ? "" : app !== "default" ? `<div class="lbl navlbl">${esc(t("map_take_me"))}</div><div class="btns">
      <a class="btn ghost" id="nav-chosen" data-app="${app}" target="_blank" rel="noopener" href="${esc(mapsUrl(spot.lat, spot.lon, { app }))}">${esc(t("open_in_maps", { app: NAMES[app] }))}</a></div>`
    : `<div class="lbl navlbl">${esc(t("map_take_me"))}</div><div class="btns two">
      <a class="btn ghost" id="nav-apple" target="_blank" rel="noopener" href="https://maps.apple.com/?daddr=${spot.lat},${spot.lon}">Apple Maps</a>
      <a class="btn ghost" id="nav-google" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${spot.lat},${spot.lon}">Google Maps</a></div>`;
  const write = ctx.state.perm !== "view";
  const sheet = openSheet(`<h2>${esc(title)}</h2>${extra?.qr?.pay || ""}${extra?.points || ""}<div class="kv">${rows.filter(Boolean).map(([k, v]) => `<div><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join("")}</div>
    ${extra?.note ? `<p class="note">${esc(extra.note)}</p>` : ""}${go}
    ${extra?.qr?.scan || ""}
    ${extra?.star ? `<div class="btns"><button class="btn ghost" id="keepplace">${esc(saveLabel(extra.star))}</button></div>` : ""}
    ${write ? `<div class="btns"><button class="btn" id="record">＋ ${esc(t("map_record"))}</button></div>` : ""}
    ${extra?.confirm ? `<div class="btns two"><button class="btn" id="place-yes">✓ ${esc(t("place_yes"))}</button><button class="btn ghost" id="place-no">✕ ${esc(t("place_no"))}</button></div>` : ""}
    ${extra?.place ? `<div class="btns"><button class="btn ghost" id="putonmap">📍 ${esc(t(spot.lat == null ? "map_put" : "map_move"))}</button></div>` : ""}
    ${extra?.penalty ? `<div class="btns"><button class="btn ghost" id="stationfee">⏱️ ${esc(t("station_fee"))}</button></div>` : ""}
    ${extra?.where ? `<div class="btns"><button class="btn ghost" id="namestation">✏️ ${esc(t("where_title"))}</button></div>` : ""}`);
  if (extra?.points) refreshLive(sheet, extra.item, extra.highlight);
  const keeping = $("#keepplace", sheet.el);
  if (keeping) keeping.onclick = () => { buzz(8); toggleSaved(extra.star); keeping.textContent = saveLabel(extra.star); starred(); };
  const scan = $("#qr-scan-station", sheet.el);
  if (scan) scan.onclick = () => { sheet.close(); openScanner(extra.station); };
  if (extra?.points) wirePoints(sheet.el, extra.item, () => sheet.close());
  if (extra?.highlight) setTimeout(lit, 420);
  const named = $("#namestation", sheet.el);
  if (named) named.onclick = () => { sheet.close(); ctx.askWhere(extra.where); };
  const fee = $("#stationfee", sheet.el);
  if (fee) fee.onclick = () => { sheet.close(); stationFee(extra.penalty); };
  const record = $("#record", sheet.el);
  if (record) record.onclick = () => { sheet.close(); ctx.record(entry); };
  const move = $("#putonmap", sheet.el);
  if (move) move.onclick = () => { sheet.close(); putOnMap(extra.place); };
  const yes = $("#place-yes", sheet.el), no = $("#place-no", sheet.el);
  if (yes) yes.onclick = () => { sheet.close(); savePlace(extra.confirm.id, extra.confirm.lat, extra.confirm.lon); };
  if (no) no.onclick = async () => { sheet.close(); if (await savePlace(extra.confirm.id, null, null)) putOnMap(extra.confirm); };
}

/** 0.5 rc 5: the sheet open, what the QR's own page says now (Home Assistant asks it at most every
 * 5 minutes): the points again, in place, when it said something new. */
async function refreshLive(sheet, item, highlight) {
  const ids = liveIds(item);
  if (!ids.length) return;
  const answer = await livePoints(ids);
  if (!answer?.changed || !sheet.el.isConnected) return;
  const fresh = await freshStation(item);
  const box = sheet.el.querySelector(".points");
  if (!fresh || !box || !sheet.el.isConnected) return;
  const made = document.createElement("div");
  made.innerHTML = pointsHtml(fresh, { write: ctx.state.perm === "edit", highlight });
  if (!made.firstElementChild) return;
  box.replaceWith(made.firstElementChild);
  wirePoints(sheet.el, fresh, () => sheet.close());
}

const penaltyText = (p) => [p.per_min != null ? `${euro(p.per_min)} ${t("card_penalty_min")}` : "", p.grace_min != null ? `${num(p.grace_min, 0)} ${t("card_grace")}` : ""].filter(Boolean).join(" · ");

/** The blocking fee of one station (both empty: the card's own terms count again). */
function stationFee(item) {
  const p = item.penalty || {};
  const field = (id, label, value) => `<div class="field"><label for="${id}">${esc(label)}</label><input id="${id}" value="${esc(value ?? "")}" inputmode="decimal" autocomplete="off"></div>`;
  const sheet = openSheet(`<h2>${esc(t("station_fee"))}</h2><p class="muted">${esc(item.name)}</p>
    <form class="form" novalidate><div class="two">${field("sf_min", `${symbol()} ${t("card_penalty_min")}`, p.per_min)}${field("sf_grace", t("card_grace"), p.grace_min)}</div>
    <p class="note">${esc(t("station_fee_hint"))}</p><div class="btns"><button class="btn" type="submit">${esc(t("save"))}</button></div></form>`);
  $("form", sheet.el).onsubmit = async (e) => {
    e.preventDefault();
    const read = (id) => { const raw = $(`#${id}`, sheet.el).value.trim(); return raw ? parseNum(raw) : null; };
    const per = read("sf_min"), grace = read("sf_grace");
    if ([per, grace].some((n) => n !== null && !(n >= 0))) return toast(t("err_required"));
    if (await post("set_station_penalty", { station: item.name, penalty_per_min: per, grace_min: grace })) sheet.close();
  };
}

function details(kind, item, { highlight = null } = {}) {
  if (kind === "mine") return openMine(item);
  const fuel = kind === "fuel";
  const rows = [
    item.address && [t("map_address"), item.address],
    item.km != null && [t("map_distance"), `${num(item.km, 1)} km`],
    ...(fuel ? grades().map((f) => [t(`grade_${f}`), item.prices[f] != null
      ? [`${euro(item.prices[f], item.currency)}/${fuelUnit(f)}`, item.served?.[f] != null && item.served[f] !== item.prices[f] ? t("map_served", { price: euro(item.served[f], item.currency) }) : "", item.price_sources?.[f] ? provider(item.price_sources[f]).name : ""].filter(Boolean).join(" · ") : "–"])
      : [
        item.operator && item.operator !== item.name && [t("map_operator"), item.operator],
        ...(item.points?.length ? [] : item.plugs.map((p) => [`${p.count}× ${p.type}`, `${p.kw ? `${num(p.kw, 0)} kW ` : ""}${p.dc ? "DC" : "AC"}`])),
        item.fit === false && [t("map_fit"), t("pt_unfit")],
        availability(item) && [t("map_availability"), availability(item)],
        [t("map_price"), priceText(item)],
        item.extra_fees && ["+", t("map_extra_fees")],
        ...(item.cards || []).map((o) => [`${o.best === item.best_price ? "✓ " : ""}💳 ${o.name} · ${t(o.network === "own" ? "net_own" : "net_roaming")}`,
          [o.ac != null ? `AC ${euro(o.ac)}` : "", o.dc != null ? `DC ${euro(o.dc)}` : ""].filter(Boolean).join(" · ")]),
        item.penalty && [t("card_blocked_row"), penaltyText(item.penalty)],
        item.mine && [t("map_my_price"), paid(item.mine)],
        item.direct_wins && ["✓", t("map_direct_wins")],
      ]),
    fuel && item.open != null && [t("map_availability"), t(item.open ? "map_open_now" : "map_closed")],
    fuel && !hasPrice("fuel", item) && item.grades?.length && [t("map_fuels"), item.grades.map((g) => t(`grade_${g}`)).join(", ")],
    fuel && fromOsm(item) && !hasPrice("fuel", item) && ["ℹ️", osmNote("fuel", item)],
    item.customers && ["⚠️", t("map_customers")],
    item.fee === false && item.price == null && ["✓", t("map_fee_free")],
    item.hours && item.hours !== "24/7" && [t("map_hours"), item.hours],
    item.hours === "24/7" && [t("map_hours"), "24/7"],
    item.price_sources?.kwh && [t("map_price_from"), provider(item.price_sources.kwh).name],
    hasPrice(kind, item) && item.price_at && [t("map_time"), [isOld(item.price_at) && oldText(item.price_at), dayOnly(item.price_at) ? extractText(item.price_at) : whenLabel(item.price_at)].filter(Boolean).join(" · ")],
    [t("map_source"), origin(item)],
    item.credit && [t("map_credit"), item.credit],
  ];
  const price = fuel ? item.prices[grade()] : item.price;
  const write = !fuel && ctx.state.perm === "edit";
  const fee = write && item.name && ctx.state.ov?.cards?.some((c) => !c.off) ? { penalty: item } : null;
  const unnamed = write && item.own && !item.name ? { where: item.entry } : null;
  pointSheet(fuel ? item.name : chargerName(item), rows, item, {
    kind: fuel ? "refuel" : "charge", station: stationName(item), price: price ?? null, lat: item.lat, lon: item.lon,
    note: fuel ? t(`grade_${grade()}`) : "",
    ...(fuel ? {} : { operator: item.operator || item.name, ac: !!item.ac_kw, dc: !!item.dc_kw }),
  }, {
    ...(unnamed || fee), star: item.lat != null ? asPlace(kind, item) : null,
    ...(fuel ? {} : { qr: stationQr(item), station: scanTarget(item), item, highlight, points: pointsHtml(item, { write: ctx.state.perm === "edit", highlight }) }),
  });
}

/** A station as Home Assistant sees it now (its points, their QR codes), found by its ID or, a
 * station another source names otherwise, by its place. null: not around the car any more. */
export async function freshStation(station) {
  try {
    const body = await auth.apiJson(`/api/car_costs/map?config_entry_id=${encodeURIComponent(ctx.state.entry)}&radius=${view.radius}&center=${centre()}`);
    const list = body.chargers || [];
    const near = (c) => station.lat != null && c.lat != null && Math.hypot(c.lat - station.lat, (c.lon - station.lon) * Math.cos(station.lat * Math.PI / 180)) * 111195 < 50;
    return list.find((c) => String(c.id) === String(station.id)) || list.find(near) || null;
  } catch (e) {
    if (e instanceof LoginRequired) ctx.relogin();
    return null;
  }
}

/** After a QR was saved: the station's sheet, with that point lit up and its "QR ✓". */
export function showStation(item, evse = null) {
  if (!item) return;
  const lit = (item.points || []).find((p) => samePoint(p.evse, evse));
  details("chargers", item, { highlight: lit ? lit.evse : null });
}

function openMine(m) {
  const write = ctx.state.perm === "edit";
  pointSheet(mineName(m), [[t("map_my_price"), paid(m)], m.km != null && [t("map_distance"), `${num(m.km, 1)} km`]], m, {
    kind: m.kind, station: m.name, price: m.price, lat: m.lat, lon: m.lon, note: "",
  }, {
    note: m.lat == null ? t("map_unplaced") : m.guess ? t("place_ask") : m.matched ? t("map_matched") : "",
    place: write ? m : null,
    confirm: write && (m.guess || m.matched) ? m : null,
  });
}

// ------------------------------------------------------- the list of sources
const regionName = (code) => { try { return new Intl.DisplayNames([lang], { type: "region" }).of(code) || code; } catch { return code; } };
const KEY_PAGES = { tankerkoenig: "https://creativecommons.tankerkoenig.de/", openchargemap: OCM_KEYS };

/** For each country: petrol stations and charging stations, with what is known of them and from
 * whom; where nothing needs a key it says so. */
function coverageHtml(rows) {
  if (!rows?.length) return "";
  const others = rows.find((r) => r.country === "*");
  const osm = (others?.everywhere || []).some((s) => s.id === "openstreetmap");
  const osmFuel = (others?.everywhere || []).some((s) => s.id === "openstreetmap_fuel");
  const said = (list) => (list.length ? `${t("cov_yes")} (${list.map((s) => s.name).join(", ")})` : t("cov_no"));
  const line = (label, value) => `<span class="covline"><span class="k">${esc(label)}</span> ${esc(value)}</span>`;
  const fuel = (r) => {
    const keyed = r.fuel_prices.filter((s) => s.key);
    return [line(t("cov_price"), said(r.fuel_prices)),
      !r.fuel_prices.length || keyed.some((s) => !s.has_key) ? line(t("cov_position"), osmFuel ? `${t("cov_yes")} (OpenStreetMap)` : t("cov_no")) : "",
      keyed.length ? `<small class="${keyed.some((s) => !s.has_key) ? "warnline" : ""}">${esc(keyed.map((s) => s.name).join(", "))}: ${esc(t(keyed.some((s) => !s.has_key) ? "cov_key_missing" : "cov_with_key"))}</small>` : ""].join("");
  };
  const chargers = (r) => {
    const places = [...(osm ? ["OpenStreetMap"] : []), ...r.charger_places.map((s) => s.name)];
    return [line(t("cov_position"), places.length ? `${t("cov_yes")} (${places.join(", ")})` : t("cov_no")),
      line(t("cov_price"), said(r.charger_prices)), line(t("cov_status"), said(r.charger_live))].join("");
  };
  const free = (r) => ![...r.fuel_prices, ...r.charger_places].some((s) => s.key);
  const row = (r) => `<div class="covrow" data-country="${esc(r.country)}"><div class="covname">${esc(r.country === "*" ? t("cov_others") : `${r.country} · ${regionName(r.country)}`)}${free(r) ? `<small>${esc(t("cov_no_signup"))}</small>` : ""}</div>
    <div class="covcell"><b>${esc(t("cov_fuel"))}</b>${fuel(r)}</div><div class="covcell"><b>${esc(t("cov_chargers"))}</b>${chargers(r)}</div></div>`;
  // 051b4: in "Keys and sources", closed until asked for
  return `<details class="group glass" id="coverage"><summary><h3>${esc(t("cov_title"))}</h3></summary>${rows.map(row).join("")}</details>`;
}

/** The keys: none is needed, each adds prices or details. */
function keysHtml(list) {
  const keyed = (list || []).filter((s) => s.key);
  if (!keyed.length) return "";
  const state = (s) => (s.state === "bad_key" ? t("src_state_bad_key") : s.state === "needs_key" ? t("cov_key_none") : t("cov_key_ok"));
  const line = (s) => `<div class="srcrow"><div class="srchead"><span>${esc(s.name)}<small>${esc(s.countries.join(", ") || t("src_everywhere"))} · ${esc(t(s.kind === "fuel" ? "map_fuel" : "map_chargers"))}</small></span><span class="vv ${s.state === "bad_key" ? "neg" : ""}">${esc(state(s))}</span></div>
    ${KEY_PAGES[s.id] ? `<a href="${esc(KEY_PAGES[s.id])}" target="_blank" rel="noopener">${esc(t("cov_get_key"))} ↗</a>` : ""}</div>`;
  return `<section class="group glass" id="keys"><h3>${esc(t("cov_optional"))}</h3><div class="footnote">${esc(t("cov_optional_note"))}</div>${keyed.map(line).join("")}</section>`;
}

/** Settings: which country has what, the optional keys, then every source of prices, its state,
 * and the words its licence asks for. */
/** 053: "in 25 min", "in 1 h": when a source that refused is asked again. */
export function waitLabel(until, now = Date.now()) {
  const min = Math.max(1, Math.ceil((Date.parse(until) - now) / 60000));
  return min < 60 ? t("src_wait_min", { n: min }) : t("src_wait_h", { n: Math.round(min / 60) });
}
const HELD = new Set(["blocked", "refused"]);

export function sourcesHtml(list, coverage, keysPart = "") {
  if (!list?.length) return keysPart;
  const state = (s) => (s.state === "unused" ? t("src_state_unused")
    : HELD.has(s.state) ? t(`src_state_${s.state}`, { wait: s.until ? waitLabel(s.until) : "", said: s.said || "" })
    : t(`src_state_${s.state}`, { time: s.at ? clockLabel(s.at) : "" }));
  const line = (s) => `<div class="srcrow"><div class="srchead"><span>${esc(s.name)}<small>${esc(s.countries.join(", ") || t("src_everywhere"))} · ${esc(t(s.kind === "fuel" ? "map_fuel" : "map_chargers"))}</small></span><span class="vv ${s.state === "error" || HELD.has(s.state) ? "neg" : ""} ${HELD.has(s.state) || s.state === "ha_sensors" ? "held" : ""}">${esc(state(s))}</span></div>
    <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.attribution)}</a><small>${esc(s.license)}</small></div>`;
  // an administrator types the keys here (keys.js); the others only see whether there is one
  return `${keysPart || keysHtml(list)}${coverageHtml(coverage)}<section class="group glass" id="sources"><h3>${esc(t("src_title"))}</h3>${list.map(line).join("")}<div class="footnote">${esc(t("src_note"))}</div></section>`;
}

// ------------------------------------------------- an entry put on the map by hand
/** From the list here, or from an entry in the log: opens the map, waiting for the spot. */
export function putOnMap(entry) {
  const kind = entry.kind === "refuel" ? "refuel" : "charge";
  placing = { id: entry.id, kind, name: entry.name || entry.station || t(kind) };
  view[kind === "refuel" ? "fuel" : "chargers"] = true;
  view.list = "closed";
  sheet?.set("closed");
  unselect();
  if (!$("#mapview")) ctx.go("map"); else draw();
  $("#mapslot")?.scrollIntoView({ block: "center", behavior: "smooth" });
}
function drawPlacing() {
  const el = $("#placebar");
  if (!el) return;
  el.hidden = !placing;
  el.innerHTML = placing ? `<span>${esc(t("map_put_hint", { name: placing.name }))}</span>
    <div class="placebtns"><button type="button" class="chip on" data-here>📍 ${esc(t("map_put_here"))}</button><button type="button" class="chip" data-cancel>${esc(t("cancel"))}</button></div>` : "";
}
async function here(button) {
  button.disabled = true;
  const where = await myPosition();
  button.disabled = false;
  if (!where) return toast(t("no_position"));
  if (placing) put(where.latitude, where.longitude);
}
/** Save the place of an entry (both empty: it was wrong). */
export const savePlace = (id, latitude, longitude) => post("update_entry", { entry_id: id, latitude, longitude });
/** Save something, then show the map as it is with it. */
async function post(service, data) {
  try {
    await auth.apiJson(`/api/services/car_costs/${service}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config_entry_id: ctx.state.entry, ...data }),
    });
  } catch (e) {
    if (e instanceof LoginRequired) ctx.relogin(); else toast(t("save_error", { msg: errorText(e.message) }));
    return false;
  }
  buzz([12, 40, 12]);
  toast(t("saved_toast"));
  staleMap();
  await ctx.refresh();
  if ($("#mapview") && (busy || !old())) await load({ quiet: true });
  return true;
}
async function put(lat, lon) {
  const m = placing;
  if (!m) return;
  placing = null;
  drawPlacing();
  const lng = ((((lon + 180) % 360) + 360) % 360) - 180;   // the map may be scrolled round the world
  await savePlace(m.id, Number(lat.toFixed(5)), Number(lng.toFixed(5)));
}
