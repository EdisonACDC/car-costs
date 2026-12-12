// The car and the map of the fake Home Assistant: the same shapes as vehicle.py and places.py.
import zlib from "node:zlib";

export const LOCK_CODE = "1234";   // the fake lock's S-PIN

const ALL = ["charge_start", "charge_stop", "charge_limit", "climate_on", "climate_off", "window_heating_on", "window_heating_off", "lock", "unlock", "honk_flash", "flash", "refresh"];

export function newCar() {
  return {
    config_entry_id: "car1", name: "Kodiaq iV", device: "Skoda Kodiaq iV", updated: new Date(Date.now() - 5 * 60000).toISOString(),
    has_image: true, image_version: "1", has_photo: false,
    battery: { level: 62, limit: { value: 80, min: 50, max: 100, step: 10 }, state: "ready", raw: "ready_for_charging", plugged: true, power_kw: null, remaining_min: null, end: null, switch: false },
    range: { electric: { value: 34, unit: "km" }, fuel: { value: 540, unit: "km" }, total: { value: 574, unit: "km" }, fuel_level: 70 },
    climate: { on: false, mode: "off", target: 21, current: 12 },
    outside_temperature: { value: 4.5, unit: "°C" }, window_heating: false,
    security: { locked: true, lock_state: "locked", needs_code: true, openings: 6, open: ["Finestrino anteriore sinistro"], open_items: [{ name: "Finestrino anteriore sinistro", kind: "window" }], data_at: new Date().toISOString(), refresh_at: null },
    location: { state: "not_home", home: false, lat: 51.621, lon: 10.662, km_home: 2.3, at: new Date(new Date().setHours(0, 5, 0, 0)).toISOString(), status: "parked", stale: false, brand: "Acme", address: null },
    commands: [...ALL],
  };
}

function apply(car, command, value) {
  const b = car.battery;
  if (command === "charge_start") Object.assign(b, { switch: true, state: "charging", raw: "charging", power_kw: 3.6, remaining_min: 135, end: new Date(Date.now() + 135 * 60000).toISOString() });
  if (command === "charge_stop") Object.assign(b, { switch: false, state: "ready", raw: "ready_for_charging", power_kw: null, remaining_min: null, end: null });
  if (command === "charge_limit") b.limit.value = value;
  if (command === "climate_on" || command === "climate_off") Object.assign(car.climate, { on: command === "climate_on", mode: command === "climate_on" ? "heat_cool" : "off" });
  if (command.startsWith("window_heating_")) car.window_heating = command.endsWith("_on");
  if (command === "lock" || command === "unlock") Object.assign(car.security, { locked: command === "lock", lock_state: command === "lock" ? "locked" : "unlocked" });
  if (command === "refresh") Object.assign(car.security, { data_at: new Date().toISOString(), locked: true, lock_state: "locked", open: [], open_items: [], refresh_at: new Date(Date.now() + 600000).toISOString() });
  car.updated = new Date().toISOString();
}

/** One command. Returns {status, body}; the car changes a moment later, like a real one. */
export function command(state, body, who) {
  const { command: name, value, code } = body || {};
  const fail = (status, error, message = error) => ({ status, body: { error, message } });
  if (!ALL.includes(name)) return fail(404, "unknown_command");
  if (name === "charge_limit" && !(value >= 50 && value <= 100)) return fail(422, "invalid");
  const log = (result) => state.activity.unshift({ at: new Date().toISOString(), who, what: name, result, detail: name === "charge_limit" ? `${value} %` : "" });
  if ((name === "lock" || name === "unlock") && code !== LOCK_CODE) { log("failed"); return fail(422, "wrong_code", "Wrong code"); }
  state.version++;
  if (state.silent) { log("sent"); return { status: 200, body: { status: "sent" } }; }
  setTimeout(() => { apply(state.car, name, value); log("ok"); state.version++; }, state.delay);
  return { status: 200, body: { status: "ok" } };
}

/** 0.5.0b7: the charging station of the QR tests (made up). */
export const QR_STATION = { id: "mb0", name: "Muster Markt", operator: "Muster Markt GmbH", address: "Beispielweg 7, Neudorf", lat: 51.6212, lon: 10.662, evse: ["DE*XYZ*E0001234"] };

/** 0.5.0b8: a station with two pillars, each a CCS cable (DC 50 kW) and a Type 2 socket (AC 22 kW);
 * the car takes 11 kW AC and 50 kW DC. As points.py describes it. Made up. */
export const POINT_PILLAR = "DE*XYZ*E0009999CS000";
const dayAgo = (n) => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);
const onePoint = (pillar, n, plug, kw, dc, status, price) => ({
  evse: `${POINT_PILLAR}${pillar}*0${n}`, short: `CS000${pillar} · 0${n}`, plugs: [{ type: plug, kw, dc }], plug, kw, dc, status, price, extra_fees: false,
  fit: true, kw_car: Math.min(kw, dc ? 50 : 11), minutes: dc ? 15 : 60, mine: null,
});
export const POINT_STATION = {
  id: "mb7", name: "Muster Markt Süd", operator: "Muster Markt GmbH", address: "Beispielweg 9, Neudorf", evse: [], fit: true, kw_car: 50,
  usual: `${POINT_PILLAR}2*01`, last: { evse: `${POINT_PILLAR}2*01`, short: "CS0002 · 01", date: dayAgo(2), price: 0.49 },
  points: [
    { ...onePoint(2, 1, "CCS", 50, true, "free", 0.49), mine: { price: 0.49, date: dayAgo(2) } },
    onePoint(1, 1, "CCS", 50, true, "busy", 0.49),
    onePoint(1, 2, "Type 2", 22, false, "free", 0.39),
    onePoint(2, 2, "Type 2", 22, false, "free", 0.39),
  ],
};
export const plainId = (id) => String(id || "").toUpperCase().replace(/[*\- ]/g, "");
/** The QR of each point: its own, else its pillar's (asked), else the station's (asked): charge_qr.qr_for_point */
export function withQr(points, codes) {
  return points.map((p) => {
    const own = codes.find((q) => q.point && plainId(q.evse) === plainId(p.evse));
    const pillar = codes.find((q) => !q.point && q.evse && plainId(p.evse).startsWith(plainId(q.evse)) && plainId(p.evse).length - plainId(q.evse).length <= 3);
    const q = own || pillar || codes.find((c) => !c.evse);
    return { ...p, qr: q ? { id: q.id, url: q.url, domain: q.domain, ask: !own } : null };
  });
}

/** 0.5.0rc1: a station whose source knows four points (plug, power) but not their codes. Made up. */
export const NAMED_SITE = "DE*ZZZ*E0004242";
export const NAMED_STATION = { id: "mb9", name: "Erfunden Handel KG", operator: "Erfunden Handel KG", address: "Beispielallee 3, Neudorf", evse: [] };
const anonymous = (plug, kw, dc) => ({ evse: null, short: null, plugs: [{ type: plug, kw, dc }], plug, kw, dc, status: null, price: null, extra_fees: false, fit: true, kw_car: Math.min(kw, dc ? 50 : 11), minutes: null, mine: null });
const shortOf = (evse) => { const parts = String(evse).split("*"); return `${parts[2].match(/[A-Z]+\d+$/)[0]} · ${parts[3]}`; };
/** The points named by my QR codes and receipts, the one still missing filled in: points.name_points */
export function namedPoints(codes, receipts, rules = null) {
  const points = [anonymous("CCS", 50, true), anonymous("Type 2", 22, false), anonymous("CCS", 50, true), anonymous("Type 2", 22, false)];
  const ids = [...new Set([...codes.filter((q) => q.point).map((q) => q.evse), ...receipts.map((r) => r.evse_id)].map((e) => e.replace(/\*0+(\d)$/, "*$1")))];
  const how = (e) => (codes.some((q) => q.point && q.evse.replace(/\*0+(\d)$/, "*$1") === e) ? "qr" : "receipt");
  const found = ids.map((e) => ({ evse: e, how: how(e) }));
  const pillars = [...new Set(found.map((f) => f.evse.split("*").slice(0, 3).join("*")))], numbers = [...new Set(found.map((f) => f.evse.split("*")[3]))].sort();
  if (found.length && pillars.length * numbers.length <= points.length) {
    for (const p of pillars) for (const n of numbers) if (found.length < points.length && !found.some((f) => f.evse === `${p}*${n}`)) found.push({ evse: `${p}*${n}`, how: "guess" });
  }
  found.sort((a, b) => a.evse.localeCompare(b.evse));
  found.forEach((f, i) => { if (points[i]) Object.assign(points[i], { evse: f.evse, short: shortOf(f.evse), code_from: f.how }); });
  for (const p of points) {
    const paid = p.evse && receipts.find((r) => r.evse_id.replace(/\*0+(\d)$/, "*$1") === p.evse);
    if (paid) p.mine = { price: Math.round((paid.total_cost / paid.kwh) * 1000) / 1000, date: paid.date };
  }
  // 0.5.0rc4 (points.sure_plug): an ID given in order does not say the plug; the user's answer does
  if (rules) {
    for (const p of points) {
      if (!p.evse) continue;
      const said = rules.plugs[plainId(p.evse)];
      if (said) {
        const dc = said !== "Type 2", kw = dc ? 50 : 22;
        Object.assign(p, { plug: said, dc, kw, plugs: [{ type: said, kw, dc }], kw_car: Math.min(kw, dc ? 50 : 11), plug_sure: true, plug_by: "user" });
        const c = rules.check;
        if (!dc && c && plainId(c.evse) === plainId(p.evse) && !(rules.seen || []).includes(c.entry)) p.plug_check = { kw: c.kw, date: c.date, entry: c.entry };
      } else Object.assign(p, { plug_sure: false, plug_guess: p.plug });
    }
  }
  return points.sort((a, b) => (b.dc - a.dc) || String(a.short || "~").localeCompare(String(b.short || "~")));
}

export const newVehicle = () => ({ car: newCar(), activity: [], version: 0, delay: 700, silent: false });

export const PICTURE = `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="300" viewBox="0 0 640 300"><path d="M60 210 Q70 160 140 150 L215 90 Q240 72 280 72 L430 72 Q470 74 500 105 L545 150 Q600 158 600 195 L600 215 Q598 228 580 228 L80 228 Q60 228 60 210 Z" fill="#5b7f9e"/><path d="M228 98 L172 150 L320 150 L320 90 L262 90 Q242 90 228 98 Z M340 90 L340 150 L500 150 L468 108 Q452 90 424 90 Z" fill="#cfe6f5"/><g fill="#1c242c"><circle cx="175" cy="228" r="45"/><circle cx="475" cy="228" r="45"/></g><g fill="#c9d1d8"><circle cx="175" cy="228" r="20"/><circle cx="475" cy="228" r="20"/></g></svg>`;

// ------------------------------------------------------------------- the map
const source = (id, kind, countries, name, attribution, state = "ok", more = {}) => ({ id, kind, countries, name, url: "https://example.org/", license: "open data", attribution, state, at: state === "ok" ? new Date().toISOString() : null, prices: false, live: false, key: false, key_required: false, ...more });
/** 053: Tankerkönig as the settings show it: "blocked" | "refused" | "ha_sensors" (made up). */
export const withHeld = (list, held) => list.map((s) => (held && s.id === "tankerkoenig" ? { ...s, state: held, said: held === "blocked" ? "Rate limit exceeded" : held === "refused" ? "apikey not found" : null, until: held === "ha_sensors" ? null : new Date(Date.now() + 25 * 60000).toISOString() } : s));
export const SOURCES = [
  source("mobidata", "charger", ["DE"], "MobiData BW", "MobiData BW (AFIR, Bundesnetzagentur)", "ok", { prices: true, live: true }),
  source("tankerkoenig", "fuel", ["DE"], "Tankerkönig", "Daten: Tankerkönig / MTS-K, CC BY 4.0", "ok", { prices: true, key: true, key_required: true }),
  source("mimit", "fuel", ["IT"], "MIMIT", "Fonte: MIMIT, Osservaprezzi carburanti – IODL 2.0", "ok", { prices: true }),
  source("openchargemap", "charger", [], "Open Charge Map", "© Open Charge Map contributors and their data providers", "needs_key", { key: true, key_required: true }),
  source("openstreetmap", "charger", [], "OpenStreetMap", "© OpenStreetMap contributors, ODbL"),
  source("openstreetmap_fuel", "fuel", [], "OpenStreetMap", "© OpenStreetMap contributors, ODbL"),
];
/** sources.coverage(): which country has what (a few of them). */
const named = (id, name, key = false, has = false) => ({ id, name, key, has_key: has });
export const COVERAGE = [
  { country: "AT", fuel_prices: [], charger_prices: [], charger_live: [], charger_places: [] },
  { country: "DE", fuel_prices: [named("tankerkoenig", "Tankerkönig", true, false)], charger_prices: [named("mobidata", "MobiData BW")], charger_live: [named("mobidata", "MobiData BW")], charger_places: [named("mobidata", "MobiData BW")] },
  { country: "FR", fuel_prices: [named("prix_carburants", "Prix des carburants")], charger_prices: [], charger_live: [], charger_places: [named("irve", "IRVE")] },
  { country: "IT", fuel_prices: [named("mimit", "MIMIT")], charger_prices: [], charger_live: [], charger_places: [] },
  { country: "*", fuel_prices: [], charger_prices: [], charger_live: [], charger_places: [], everywhere: [named("openchargemap", "Open Charge Map", true, false), named("openstreetmap", "OpenStreetMap"), named("openstreetmap_fuel", "OpenStreetMap")] },
];

/** Italy (0.5.1b1: Vercelli): yesterday's prices at 8, LPG and CNG; the charging stations only
 * OpenStreetMap knows, without prices (demo data, invented). */
function italy(url, now, ocmBad = false, priceDays = 1, tkHeld = null) {
  const radius = Number(url.searchParams.get("radius") || 10);
  const home = { lat: 45.3206, lon: 8.4187 };
  const morningDay = new Date(); morningDay.setDate(morningDay.getDate() - priceDays);  // 052b2: station.priceDays
  // 052: MIMIT's time is the day of the extraction, without an hour, as Home Assistant gives it
  const pad = (n) => String(n).padStart(2, "0");
  const extracted = `${morningDay.getFullYear()}-${pad(morningDay.getMonth() + 1)}-${pad(morningDay.getDate())}T00:00:00+01:00`;
  const morning = { toISOString: () => extracted };
  const pump = (id, name, dlat, km, prices, served = {}) => ({ id, name, address: "Via Esempio 1, Vercelli", lat: home.lat + dlat, lon: home.lon + dlat, km, open: null, prices, served, source: "mimit", provider: "mimit", country: "IT", currency: "EUR", price_at: morning.toISOString() });
  const osm = (id, dlat, dlon, km, o) => ({ id, name: null, operator: null, address: "", lat: home.lat + dlat, lon: home.lon + dlon, km, total: 2, free: null, price: null, extra_fees: false, price_text: null, fee: null, customers: false, hours: null,
    source: "openstreetmap", provider: "openstreetmap", country: "IT", currency: "EUR", price_at: null, credit: "© OpenStreetMap contributors, ODbL", ac_kw: null, dc_kw: null, plugs: [], mine: null, fit: null, kw_car: null, points: [], cards: [], qr: [], ...o });
  return {
    center: { ...home, kind: "home" }, car: null, home, radius, mine: [], country: "IT",
    chargers: [
      osm("osmn1", 0.003, -0.002, 0.4, { name: "Ricarica Esempio", operator: "Energia Esempio", total: 4, ac_kw: 22, plugs: [{ type: "Type 2", kw: 22, dc: false, count: 4 }], fit: true, kw_car: 11, hours: "24/7" }),
      osm("osmn2", -0.006, 0.004, 0.8, { name: "Stazione Prova", operator: "Rete Prova", ac_kw: 22, dc_kw: 50, plugs: [{ type: "CCS", kw: 50, dc: true, count: 1 }, { type: "Type 2", kw: 22, dc: false, count: 1 }], fit: true, kw_car: 50 }),
      osm("osmn3", 0.009, 0.007, 1.2, { name: "Colonnine Demo", operator: "Colonnine Demo" }),
      osm("osmn4", -0.011, -0.012, 1.6, { name: "Parcheggio Centro Demo", operator: "Centro Demo", customers: true, ac_kw: 11, plugs: [{ type: "Type 2", kw: 11, dc: false, count: 2 }], fit: true, kw_car: 11, fee: false }),
    ].filter((c) => c.km <= radius),
    fuel: [pump("it1", "Pompa Esempio", 0.004, 0.6, { e5: 1.749, diesel: 1.659, lpg: 0.729 }, { e5: 1.939 }), pump("it2", "Distributore Prova", -0.01, 1.5, { e5: 1.719, cng: 1.459 }),
      { id: "osmn9", name: "Benzina Demo", address: "Corso Esempio 5, Vercelli", lat: home.lat - 0.004, lon: home.lon + 0.009, km: 0.8, open: null, prices: {}, grades: ["e5", "diesel", "lpg"], hours: "Mo-Sa 07:00-19:30", source: "openstreetmap", provider: "openstreetmap_fuel", country: "IT", currency: "EUR", price_at: null, credit: "© OpenStreetMap contributors, ODbL" }],
    updated: { chargers: null, fuel: morning.toISOString() }, stale: { chargers: null, fuel: null },
    sources: ["mimit", "openstreetmap", "openstreetmap_fuel"], errors: ocmBad ? ["ocm_bad_key"] : [], coverage: COVERAGE,
    providers: SOURCES.map((s) => ({ ...s, at: now, ...(ocmBad && s.id === "openchargemap" ? { state: "bad_key", at: null } : {}),
 })).map((s) => withHeld([s], tkHeld)[0]),
  };
}

/** 0.5.1b5: Overpass slow. The first `station.slowOsm` answers have only what came at once
 * (MIMIT, an Open Charge Map station) and say OpenStreetMap is still coming; then everything. */
function slowOsm(data, station) {
  const ocm = { ...data.chargers[0], id: "ocm1", name: "Ricarica Corso Demo", operator: "Operatore Demo", lat: data.home.lat + 0.005, lon: data.home.lon + 0.006, km: 0.7, source: "openchargemap", provider: "openchargemap", credit: "Open Charge Map (demo)", hours: null };
  if (station.slowOsm == null) return data;
  const all = { ...data, chargers: [ocm, ...data.chargers], sources: ["mimit", "openchargemap", ...data.sources.filter((s) => s !== "mimit")] };
  if (!(station.slowOsm > 0)) return { ...all, pending: { chargers: [], fuel: [] } };
  station.slowOsm -= 1;
  const osm = (i) => String(i.provider).startsWith("openstreetmap");
  return { ...all, chargers: all.chargers.filter((i) => !osm(i)), fuel: all.fuel.filter((i) => !osm(i)), sources: ["mimit", "openchargemap"], pending: { chargers: ["openstreetmap"], fuel: ["openstreetmap_fuel"] } };
}

/** Around a place that was searched for: the same stations, moved there. */
function there(url, data) {
  if (url.searchParams.get("center") !== "place") return data;
  const at = { lat: Number(url.searchParams.get("lat")), lon: Number(url.searchParams.get("lon")) };
  const moved = (i) => ({ ...i, lat: at.lat + (i.lat - data.center.lat), lon: at.lon + (i.lon - data.center.lon) });
  return { ...data, center: { ...at, kind: "place" }, chargers: data.chargers.map(moved), fuel: data.fuel.map(moved), mine: [] };
}

export function mapData(url, log, station = {}, db = {}) {
  return there(url, aroundHome(url, log, station, db));
}

function aroundHome(url, log, station, db) {
  if (station.italy) return slowOsm(italy(url, new Date().toISOString(), !!station.ocmBad, station.priceDays ?? 1, station.tkHeld), station);
  const radius = Number(url.searchParams.get("radius") || 10);
  const kind = url.searchParams.get("center") === "home" ? "home" : "car";
  const home = { lat: 51.623, lon: 10.69 }, car = { lat: 51.621, lon: 10.662, at: new Date(new Date().setHours(0, 5, 0, 0)).toISOString(), status: "parked" };
  const charger = (id, name, dlat, dlon, o) => ({ id, name, operator: name.split(" ")[0], address: "Hauptstraße 12, Neudorf", lat: car.lat + dlat, lon: car.lon + dlon, total: 2, free: 1, price: null, extra_fees: false, price_text: null, source: "mobidata", provider: "mobidata", country: "DE", currency: "EUR", price_at: new Date().toISOString(), ac_kw: 22, dc_kw: null, plugs: [{ type: "Type 2", kw: 22, dc: false, count: 2 }], mine: null, km: 1, fit: true, kw_car: 11, points: [], ...o });
  const paid = log.find((e) => e.station === "EnBW Neudorf");
  const mine = paid ? { price: Math.round((paid.total_cost / paid.kwh) * 1000) / 1000, date: paid.date } : null;
  const chargers = [
    charger("mb1", "EnBW Neudorf", 0.004, 0.006, { km: 0.6, price: 0.59, dc_kw: 150, ac_kw: null, total: 4, free: 3, plugs: [{ type: "CCS", kw: 150, dc: true, count: 4 }], mine }),
    charger("mb2", "Stadtwerk Mittelland", -0.012, 0.011, { km: 1.6, price: 0.49 }),
    charger("mb3", "Ladepark Waldhofen", 0.021, -0.019, { km: 2.7, free: 0, price: 0.45, extra_fees: true }),
    charger("mb4", "Autohaus Beispiel", -0.028, -0.024, { km: 3.6, free: null, total: 1, ac_kw: null, dc_kw: 50, fit: false, kw_car: null, plugs: [{ type: "CHAdeMO", kw: 50, dc: true, count: 1 }] }),
    charger("mb5", "Fern Ladestation", 0.06, 0.07, { km: 8.4, price: 0.69 }),
  ].filter((c) => c.km <= radius);
  // 0.5.0b7: a station right by the car, with charge point IDs, and the QR codes saved for it
  if (station.qrStation) chargers.unshift(charger(QR_STATION.id, QR_STATION.name, 0.0002, 0, { ...QR_STATION, lat: car.lat + 0.0002, lon: car.lon, km: 0.02, price: 0.55 }));
  // 0.5.0b8: four charge points, and a station whose plugs the car does not take
  if (station.pointStation) {
    chargers.unshift(charger(POINT_STATION.id, POINT_STATION.name, 0.00015, 0, { ...POINT_STATION, lat: car.lat + 0.00015, lon: car.lon, km: 0.02, price: 0.39, dc_kw: 50, total: 4, free: 3,
      plugs: [{ type: "CCS", kw: 50, dc: true, count: 2 }, { type: "Type 2", kw: 22, dc: false, count: 2 }] }));
    chargers.push(charger("mb8", "Nur CHAdeMO", 0.003, -0.002, { km: 0.4, price: 0.59, ac_kw: null, dc_kw: 50, fit: false, kw_car: null, plugs: [{ type: "CHAdeMO", kw: 50, dc: true, count: 1 }] }));
  }
  // 0.5.0rc1: four points without codes; my QR codes and my receipt name them
  if (station.namedStation) {
    const receipts = log.filter((e) => e.evse_id && e.evse_id.startsWith(NAMED_SITE));
    const last = receipts.at(-1);
    const named = charger(NAMED_STATION.id, NAMED_STATION.name, 0.0001, 0, { ...NAMED_STATION, lat: car.lat + 0.0001, lon: car.lon, km: 0.01, price: 0.75, price_text: null, dc_kw: 50, total: 4, free: null,
      plugs: [{ type: "CCS", kw: 50, dc: true, count: 2 }, { type: "Type 2", kw: 22, dc: false, count: 2 }],
      mine: last ? { price: Math.round((last.total_cost / last.kwh) * 1000) / 1000, date: last.date, card: null } : null,
      last: last ? { evse: last.evse_id, short: shortOf(last.evse_id), date: last.date, price: Math.round((last.total_cost / last.kwh) * 1000) / 1000 } : null });
    named.points = namedPoints((db.qr || []).filter((q) => q.station === NAMED_STATION.id), receipts, station.plugRules ? { plugs: db.plugs || {}, check: station.plugCheck, seen: db.plugSeen } : null);
    // 0.5.0rc5 (points.live, points.compare): what the QR's own page said
    if (station.live) {
      for (const p of named.points) { const o = p.evse && station.live.points[plainId(p.evse)]; if (o) Object.assign(p, o); }
      named.compare = station.live.compare;
    }
    chargers.unshift(named);
  }
  for (const c of chargers) c.qr = (db.qr || []).filter((q) => q.station === c.id);
  for (const c of chargers) if (c.points?.length) c.points = withQr(c.points, c.qr);
  const pump = (id, name, dlat, dlon, km, e10, open = true) => ({ id, name, address: "Waldstraße 3, Neudorf", lat: car.lat + dlat, lon: car.lon + dlon, km, open, prices: { e10, e5: e10 == null ? null : e10 + 0.06, diesel: e10 == null ? null : e10 - 0.09 }, source: "tankerkoenig", provider: "tankerkoenig", country: "DE", currency: "EUR", price_at: new Date().toISOString() });
  const fuel = [pump("tk1", "ARAL", 0.009, -0.007, 1.1, 1.769), pump("tk2", "Shell", -0.006, 0.018, 1.5, 1.699), pump("tk3", "Esso", 0.018, 0.024, 2.7, 1.649, false)].filter((f) => f.km <= radius);
  const paidList = mine ? [{ id: paid.id, name: "EnBW Neudorf", lat: car.lat + 0.004, lon: car.lon + 0.006, km: 0.6, matched: false, kind: "charge", guess: false, ...mine }] : [];
  const lost = station.unplaced && log.find((e) => e.id === "e4");
  if (lost) paidList.push({ id: lost.id, name: "Muster Handels KG Beispielhausen", lat: lost.latitude ?? null, lon: lost.longitude ?? null, km: lost.latitude ? 1.2 : null, price: 0.49, date: lost.date, matched: false, kind: "charge", guess: !!lost.place_guess });
  const now = new Date().toISOString();
  // the cards, as places.py adds them: Home Assistant says what each asks at each station
  const switched = (db.cards || []).filter((k) => !k.off);
  if (switched.length) for (const c of chargers) {
    c.cards = switched.map((k) => { const own = String(k.network || "").toLowerCase().split(",").some((n) => n.trim() && c.name.toLowerCase().includes(n.trim()));
      const head = own ? "price" : "roaming", ac = c.ac_kw ? k[`${head}_ac`] : null, dc = c.dc_kw ? k[`${head}_dc`] : null;
      return { id: k.id, name: k.name, network: own ? "own" : "roaming", ac, dc, best: Math.min(...[ac, dc].filter((v) => v != null)) }; }).sort((a, b) => a.best - b.best);
    c.penalty = db.penalties?.[c.name.toLowerCase()] || null;
    c.best_price = Math.min(...[c.price, c.mine?.price, ...c.cards.map((o) => o.best)].filter((v) => v != null));
    const direct = Math.min(...[c.price, c.mine?.price].filter((v) => v != null));
    c.direct_wins = c.cards.length > 0 && direct < c.cards[0].best;
  }
  if (db.cards?.length && chargers[4]) { chargers[4].price = 0.89; chargers[4].best_price = 0.75; }
  if (db.cards?.length && chargers[3]) chargers[3].mine = { price: 0.49, date: now.slice(0, 10) };
  if (db.cards?.length && chargers[3]) { chargers[3].cards = []; chargers[3].best_price = null; }
  if (station.own) {   // places.py: where the car charged and no source has a station
    const e = log.find((x) => x.id === "a0f1e2d3c4");
    const price = Math.round((e.total_cost / e.kwh) * 1000) / 1000;
    const offers = switched.map((k) => ({ id: k.id, name: k.name, network: "roaming", ac: k.roaming_ac, dc: null, best: k.roaming_ac }));
    chargers.push(charger("owna0f1e2d3c4", e.station || "", 0.0012, -0.0015, { own: true, entry: e.id, operator: null, address: "", source: "own", provider: "own", km: 0.3, total: null, free: null, ac_kw: null, plugs: [], mine: { price, date: e.date, card: false }, cards: offers, best_price: price, direct_wins: offers.length > 0 && price < offers[0].best }));
    chargers.push(charger("mb9", "Ohne Preis", 0.002, 0.003, { km: 0.4, cards: [], best_price: null }));
  }
  // 0.5.1b3: OpenStreetMap neither from GitHub nor from Overpass, nothing kept
  if (station.osmDown) return {
    center: { ...(kind === "car" ? car : home), kind }, car, home, radius, chargers: [], fuel,
    mine: paidList, updated: { chargers: null, fuel: now }, stale: { chargers: null },
    sources: ["tankerkoenig"], errors: ["osm_unavailable"], providers: SOURCES, coverage: COVERAGE, country: "DE",
  };
  if (station.chargersDown) return {
    center: { ...(kind === "car" ? car : home), kind }, car, home, radius, chargers: [], fuel,
    mine: paidList, updated: { chargers: null, fuel: now }, stale: { chargers: null },
    sources: ["tankerkoenig"], errors: ["chargers_failed"], providers: SOURCES, coverage: COVERAGE, country: "DE",
  };
  return {
    stale: { chargers: null },
    center: { ...(kind === "car" ? car : home), kind }, car, home, radius, chargers, fuel,
    mine: paidList, updated: { chargers: now, fuel: now },
    sources: ["mobidata", "tankerkoenig"], errors: [], providers: SOURCES, coverage: COVERAGE, country: "DE",
  };
}

// A drawn map tile (no real map is fetched in tests): pale ground, a few streets, a river.
function png(size, pixel) {
  const raw = Buffer.alloc(size * (size * 3 + 1));
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) raw.set(pixel(x, y), y * (size * 3 + 1) + 1 + x * 3);
  const crc = (buf) => { let c = ~0; for (const b of buf) { c ^= b; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); } return ~c >>> 0; };
  const chunk = (type, data) => { const out = Buffer.alloc(data.length + 12); out.writeUInt32BE(data.length); out.write(type, 4); data.copy(out, 8); out.writeUInt32BE(crc(out.subarray(4, data.length + 8)), data.length + 8); return out; };
  const head = Buffer.alloc(13); head.writeUInt32BE(size); head.writeUInt32BE(size, 4); head.set([8, 2, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}
export const TILE = png(256, (x, y) => {
  if (Math.abs(y - (180 + 30 * Math.sin(x / 40.8))) < 7) return [170, 205, 232];
  if (Math.abs((x + y) % 256 - 128) < 4) return [255, 214, 120];
  if (x % 85 < 3 || y % 64 < 3) return [255, 255, 255];
  return [232, 232, 224];
});
