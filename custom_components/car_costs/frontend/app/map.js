/* The "Map" tab: charging stations, petrol stations and the prices paid before, around the car or
 * home. The data and even the map tiles come through Home Assistant: the browser talks to nobody
 * else (only "Navigate" opens Apple or Google Maps, when tapped). */

import * as auth from "./auth.js?v=0.4.0b1";
import { LoginRequired, ApiError } from "./auth.js?v=0.4.0b1";
import { t, num, symbol, shortDate } from "./i18n.js?v=0.4.0b1";
import { $, esc, buzz, openSheet, errorText } from "./ui.js?v=0.4.0b1";

let ctx; // { state, relogin, record }
export function initMap(c) { ctx = c; }

const RADII = [5, 10, 25];
const FUELS = ["e10", "e5", "diesel"];
const STALE = 5 * 60000;
const SHOWN = 12;
const store = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { /* blocked */ } return null; };

const view = {
  radius: RADII.includes(Number(store("car_costs_map_radius"))) ? Number(store("car_costs_map_radius")) : 10,
  center: "car",
  chargers: true,
  fuel: true,
  grade: FUELS.includes(store("car_costs_fuel")) ? store("car_costs_fuel") : "e10",
  more: { chargers: false, fuel: false },
};
let data = null, dataKey = "", fetched = 0, failed = "", job = 0;
let box = null, map = null, layer = null, fitted = "";

export function setCenter(center) { view.center = center === "home" ? "home" : "car"; }

// ------------------------------------------------------------------ Leaflet
let leaflet = null;
function loadLeaflet() {
  return (leaflet ||= new Promise((resolve, reject) => {
    const css = document.createElement("link");
    css.rel = "stylesheet"; css.href = "vendor/leaflet.css?v=0.4.0b1";
    document.head.prepend(css);
    const script = document.createElement("script");
    script.src = "vendor/leaflet.js?v=0.4.0b1";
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
  new Tiles({ maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>' }).addTo(to);
  to.attributionControl.setPrefix(false);
}

const pin = (L, spot, html, cls, onTap) => {
  const marker = L.marker([spot.lat, spot.lon], { icon: L.divIcon({ className: "pinwrap", html: `<span class="pin ${cls}">${html}</span>`, iconSize: [0, 0] }), zIndexOffset: cls.includes("best") || cls.includes("car") ? 1000 : 0 });
  if (onTap) marker.on("click", onTap);
  return marker;
};

// ---------------------------------------------------------------- mini map
let mini = null, miniBox = null, miniMarker = null;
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
    miniMarker = pin(L, where, "🚙", "car").addTo(mini);
  } else {
    slot.append(miniBox);
    miniMarker.setLatLng([where.lat, where.lon]);
    mini.setView([where.lat, where.lon], 15, { animate: false });
  }
  mini.invalidateSize();
}

// -------------------------------------------------------------------- data
const key = () => `${ctx.state.entry}|${view.radius}|${view.center}`;

async function load() {
  const mine = ++job, wanted = key();
  failed = "";
  if (dataKey !== wanted) data = null;
  draw();
  try {
    const body = await auth.apiJson(`/api/car_costs/map?config_entry_id=${encodeURIComponent(ctx.state.entry)}&radius=${view.radius}&center=${view.center}`);
    if (mine !== job) return;
    data = body; dataKey = wanted; fetched = Date.now();
  } catch (e) {
    if (e instanceof LoginRequired) return ctx.relogin();
    if (mine !== job) return;
    failed = e instanceof ApiError ? errorText(e.message) : t("unreachable");
    dataKey = wanted; fetched = 0;
  }
  draw();
}

export const mapHtml = () => `<header class="top"><div><h1>${esc(t("nav_map"))}</h1></div></header><div id="mapview"></div>`;

export function mountMap() {
  const stale = dataKey !== key() || (!failed && data && Date.now() - fetched > STALE);
  if (stale) load(); else draw();
}

// ----------------------------------------------------------------- drawing
const euro = (p) => `${num(p, 3)} €`;
const paid = (m) => t("map_paid", { price: `${num(m.price, 2)} ${symbol()}/kWh`, date: shortDate(m.date) });
const priceOf = (kind, item) => (kind === "fuel" ? item.prices[view.grade] : item.price);
const byPrice = (kind) => (a, b) => (priceOf(kind, a) ?? 99) - (priceOf(kind, b) ?? 99) || (a.km ?? 999) - (b.km ?? 999);
function cheapest(kind, list) {
  const priced = list.filter((i) => priceOf(kind, i) != null && i.open !== false);
  return priced.length ? priced.sort(byPrice(kind))[0].id : null;
}

function power(c) {
  return [c.dc_kw ? `DC ${num(c.dc_kw, 0)} kW` : "", c.ac_kw ? `AC ${num(c.ac_kw, 0)} kW` : ""].filter(Boolean).join(" · ");
}
const availability = (c) => (c.free == null ? t("map_unknown_free", { n: c.total }) : t("map_free", { free: c.free, n: c.total }));
const priceText = (c) => (c.price != null ? `${euro(c.price)}/kWh${c.extra_fees ? " +" : ""}` : c.price_text || t("map_no_price"));

function row(kind, item, best) {
  const fuel = kind === "fuel";
  const price = priceOf(kind, item);
  const sub = [item.km != null ? `${num(item.km, 1)} km` : "", fuel ? (item.open === false ? t("map_closed") : item.address) : [power(item), availability(item)].filter(Boolean).join(" · ")].filter(Boolean).join(" · ");
  const right = fuel ? (price != null ? euro(price) : "–") : price != null ? `${euro(price)}${item.extra_fees ? " +" : ""}` : "";
  const note = !fuel && price == null ? item.price_text || t("map_no_price") : "";
  const mine = !fuel && item.mine ? paid(item.mine) : "";
  return `<button class="row place ${item.id === best ? "best" : ""}" data-place="${esc(item.id)}" data-kind="${kind}"><div class="badge">${fuel ? "⛽" : "🔌"}</div>
    <div class="m"><div class="t">${esc(item.name)}</div><div class="d">${esc(sub)}</div>${note || mine ? `<div class="d">${esc([note, mine].filter(Boolean).join(" · "))}</div>` : ""}</div>
    <div class="p">${esc(right)}${item.id === best ? `<small>${esc(t("map_cheapest"))}</small>` : ""}</div></button>`;
}

function section(kind, title, list) {
  const sorted = [...list].sort(byPrice(kind));
  const best = cheapest(kind, list);
  const shown = view.more[kind] ? sorted : sorted.slice(0, SHOWN);
  return `<div class="sec"><h2>${esc(title)}</h2>${sorted.length > SHOWN ? `<button data-more="${kind}">${esc(view.more[kind] ? t("map_less") : t("map_more", { n: sorted.length }))}</button>` : ""}</div>
    <section class="list glass" id="list-${kind}">${shown.length ? shown.map((i) => row(kind, i, best)).join("") : `<div class="empty">${esc(t("map_none"))}</div>`}</section>`;
}

function lists() {
  if (failed) return `<div class="empty">${esc(failed)}<div class="btns"><button class="btn ghost" data-again>${esc(t("retry"))}</button></div></div>`;
  if (!data) return `<div class="empty"><div class="spin"></div>${esc(t("loading"))}</div>`;
  const notes = data.errors.map((e) => `<div class="note warn">${esc(t(`map_${e}`))}</div>`).join("");
  const mine = data.mine.length ? `<div class="sec"><h2>${esc(t("map_mine"))}</h2></div><section class="list glass" id="list-mine">${data.mine.slice(0, 8).map((m, i) => `<button class="row" data-mine="${i}"><div class="badge">💶</div>
    <div class="m"><div class="t">${esc(m.name)}</div><div class="d">${esc([m.km != null ? `${num(m.km, 1)} km` : "", paid(m)].filter(Boolean).join(" · "))}</div></div></button>`).join("")}</section>` : "";
  const credit = data.sources.map((s) => ({ mobidata: "MobiData BW (AFIR, Bundesnetzagentur)", openchargemap: "Open Charge Map", tankerkoenig: "Tankerkönig (CC BY 4.0)", home_assistant: "Home Assistant" })[s]).filter(Boolean);
  return `${notes}${view.chargers ? section("chargers", t("map_chargers"), data.chargers) : ""}${view.fuel ? section("fuel", t("map_fuel"), data.fuel) : ""}${mine}
    ${credit.length ? `<div class="footnote">${esc(t("map_data"))} ${esc(credit.join(" · "))}</div>` : ""}`;
}

function controls() {
  const chip = (attr, value, on, label) => `<button class="chip ${on ? "on" : ""}" data-${attr}="${value}">${esc(label)}</button>`;
  const noCar = data && !data.car;
  return `<div class="chips">${noCar ? "" : chip("center", "car", view.center === "car", `🚙 ${t("map_center_car")}`)}${chip("center", "home", view.center === "home" || noCar, `🏠 ${t("place_home")}`)}
      ${RADII.map((r) => chip("radius", r, view.radius === r, `${r} km`)).join("")}</div>
    <div class="chips">${chip("layer", "chargers", view.chargers, `🔌 ${t("map_chargers")}`)}${chip("layer", "fuel", view.fuel, `⛽ ${t("map_fuel")}`)}
      ${view.fuel ? FUELS.map((f) => chip("grade", f, view.grade === f, t(`grade_${f}`))).join("") : ""}</div>`;
}

function draw() {
  const el = $("#mapview");
  if (!el) return;
  el.innerHTML = `${controls()}<div id="mapslot" class="glass"></div><div id="maplist">${lists()}</div>`;
  el.onclick = tap;
  showMap($("#mapslot", el));
}

async function showMap(slot) {
  let L;
  try { L = await loadLeaflet(); } catch { slot.remove(); return; }
  if (!slot.isConnected) return;
  if (!map) {
    box = document.createElement("div");
    box.className = "mapbox";
    slot.append(box);
    map = L.map(box, { zoomControl: true });
    addTiles(L, map);
    map.setView([51, 10], 6);
    layer = L.layerGroup().addTo(map);
  } else slot.append(box);
  map.invalidateSize();
  layer.clearLayers();
  if (!data) return;
  const c = data.center;
  if (fitted !== dataKey) {
    fitted = dataKey;
    map.fitBounds(L.latLng(c.lat, c.lon).toBounds(data.radius * 2000), { animate: false });
  }
  L.circle([c.lat, c.lon], { radius: data.radius * 1000, color: "#1f9d6b", weight: 1, fill: false }).addTo(layer);
  pin(L, data.home, "🏠", "home").addTo(layer);
  if (data.car) pin(L, data.car, "🚙", "car").addTo(layer);
  const add = (kind, list) => {
    const best = cheapest(kind, list);
    for (const item of list) {
      if (item.lat == null) continue;
      const price = priceOf(kind, item);
      const label = `${kind === "fuel" ? "⛽" : "⚡"}${price != null ? ` ${num(price, 2)}` : ""}`;
      const cls = `${kind === "fuel" ? "fuel" : "ch"} ${item.id === best ? "best" : ""} ${kind !== "fuel" && item.free === 0 ? "busy" : ""} ${item.mine ? "mine" : ""}`;
      pin(L, item, label, cls, () => openPoint(kind, item)).addTo(layer);
    }
  };
  if (view.chargers) add("chargers", data.chargers);
  if (view.fuel) add("fuel", data.fuel);
  // paid places that no source knows
  data.mine.forEach((m) => {
    if (m.lat == null || data.chargers.some((ch) => ch.mine && Math.abs(ch.lat - m.lat) < 0.001 && Math.abs(ch.lon - m.lon) < 0.001)) return;
    pin(L, m, `💶 ${num(m.price, 2)}`, "mine", () => openMine(m)).addTo(layer);
  });
}

function tap(e) {
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  if (d.again !== undefined) return load();
  if (d.center) { view.center = d.center; buzz(4); return load(); }
  if (d.radius) { view.radius = Number(d.radius); store("car_costs_map_radius", d.radius); buzz(4); return load(); }
  if (d.layer) { view[d.layer] = !view[d.layer]; buzz(4); return draw(); }
  if (d.grade) { view.grade = d.grade; store("car_costs_fuel", d.grade); buzz(4); return draw(); }
  if (d.more) { view.more[d.more] = !view.more[d.more]; return draw(); }
  if (d.mine !== undefined) return openMine(data.mine[Number(d.mine)]);
  if (d.place) {
    const item = (d.kind === "fuel" ? data.fuel : data.chargers).find((i) => i.id === d.place);
    if (item) openPoint(d.kind, item);
  }
}

// ------------------------------------------------------------- one place
const stationName = (item) => [item.name, item.address].filter(Boolean).join(" · ").slice(0, 80);

function pointSheet(title, rows, spot, entry) {
  buzz(5);
  const go = spot?.lat != null ? `<div class="lbl navlbl">${esc(t("map_navigate"))}</div><div class="btns two">
      <a class="btn ghost" id="nav-apple" target="_blank" rel="noopener" href="https://maps.apple.com/?daddr=${spot.lat},${spot.lon}">Apple Maps</a>
      <a class="btn ghost" id="nav-google" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${spot.lat},${spot.lon}">Google Maps</a></div>` : "";
  const sheet = openSheet(`<h2>${esc(title)}</h2><div class="kv">${rows.filter(Boolean).map(([k, v]) => `<div><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join("")}</div>
    ${go}${ctx.state.perm === "view" ? "" : `<div class="btns"><button class="btn" id="record">＋ ${esc(t("map_record"))}</button></div>`}`);
  const record = $("#record", sheet.el);
  if (record) record.onclick = () => { sheet.close(); ctx.record(entry); };
}

function openPoint(kind, item) {
  const fuel = kind === "fuel";
  const rows = [
    item.address && [t("map_address"), item.address],
    item.km != null && [t("map_distance"), `${num(item.km, 1)} km`],
    ...(fuel ? FUELS.map((f) => [t(`grade_${f}`), item.prices[f] != null ? `${euro(item.prices[f])}/L` : "–"])
      : [
        item.operator && item.operator !== item.name && [t("map_operator"), item.operator],
        ...item.plugs.map((p) => [`${p.count}× ${p.type}`, `${p.kw ? `${num(p.kw, 0)} kW ` : ""}${p.dc ? "DC" : "AC"}`]),
        [t("map_availability"), availability(item)],
        [t("map_price"), priceText(item)],
        item.extra_fees && ["+", t("map_extra_fees")],
        item.mine && [t("map_mine"), paid(item.mine)],
      ]),
    fuel && item.open != null && [t("map_availability"), t(item.open ? "map_open_now" : "map_closed")],
  ];
  const price = fuel ? item.prices[view.grade] : item.price;
  pointSheet(item.name, rows, item, {
    kind: fuel ? "refuel" : "charge", station: stationName(item), price: price ?? null, lat: item.lat, lon: item.lon,
    note: fuel ? t(`grade_${view.grade}`) : "",
  });
}

function openMine(m) {
  pointSheet(m.name, [[t("map_mine"), paid(m)], m.km != null && [t("map_distance"), `${num(m.km, 1)} km`]], m, {
    kind: "charge", station: m.name, price: m.price, lat: m.lat, lon: m.lon, note: "",
  });
}

