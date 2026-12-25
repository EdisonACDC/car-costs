// A tiny fake Home Assistant for the web app: static files, OAuth, and the car_costs API with demo data.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { newVehicle, command, mapData, SOURCES, withHeld, COVERAGE, PICTURE, TILE, QR_STATION, POINT_STATION, withQr, plainId } from "./fake_car.mjs";
// 0.5.0rc1: what an older version saved without its code gets it (charge_qr.migrate)
const completed = (q) => ({ ...q, short: q.short || (q.evse ? shortCode(q.evse) : null) });

/** "CS0002 · 01" from "DE*XYZ*E0009999CS0002*01", as points.py writes it. */
const shortCode = (id) => {
  const parts = String(id || "").split("*");
  if (parts.length < 3) return null;
  const m = parts[2].match(/[A-Z]+\d+$/);
  const pillar = m && m.index > 0 ? m[0] : parts[2].slice(1).slice(-6);
  return parts.length >= 4 ? `${pillar} · ${parts.slice(3).join("*")}` : pillar;
};

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../custom_components/car_costs/frontend");
export const FRONTEND_DIR = FRONTEND;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png", ".webmanifest": "application/manifest+json", ".svg": "image/svg+xml" };

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const ago = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return d; };
const r2 = (n) => Math.round(n * 100) / 100;

function seed() {
  const E = (n, kind, o) => ({ id: `e${n}`, kind, date: iso(ago(o.ago)), created: `${iso(ago(o.ago))}T1${n % 10}:00:00`, odometer: null, station: null, note: null, source: "manual", image: null, has_image: false, ...o });
  const log = [
    E(1, "refuel", { ago: 0, liters: 38.2, total_cost: 67.5, station: "Aral · Super E10", source: "receipt", image: "x", has_image: true }),
    E(2, "charge", { ago: 2, kwh: 18.4, total_cost: 10.1, station: "EnBW Neudorf", location: "public" }),
    E(3, "refuel", { ago: 11, liters: 12.4, total_cost: 21.9, station: "Shell Neudorf" }),
    E(4, "charge", { ago: 17, kwh: 32.0, total_cost: 17.6, station: "Ionity Kassel", location: "public", source: "receipt", image: "x", has_image: true }),
    E(5, "refuel", { ago: 26, liters: 7.4, total_cost: 12.9, station: "Aral · Super E10" }),
    E(6, "charge", { ago: 33, kwh: 21.0, total_cost: 6.3, location: "home" }),
    E(7, "refuel", { ago: 48, liters: 5.9, total_cost: 10.4, station: "Esso Beispielhausen" }),
    E(8, "charge", { ago: 55, kwh: 24.6, total_cost: 13.5, station: "EnBW Neudorf", location: "public" }),
    E(9, "refuel", { ago: 73, liters: 4.7, total_cost: 8.2, station: "Shell Neudorf" }),
    E(10, "charge", { ago: 84, kwh: 40.0, total_cost: 22.0, station: "Ionity Kassel", location: "public" }),
  ];
  const homeDaily = [1, 2, 4, 9, 20, 30, 41, 52, 63, 77].map((a) => ({ date: iso(ago(a)), kwh: r2(8 + (a % 7)), cost: r2((8 + (a % 7)) * 0.32) }));
  const daily = [];
  for (let a = 91; a >= 0; a--) {
    const f = (92 - a) / 92;
    daily.push({ date: iso(ago(a)), km: Math.round(4860 * f), energy_cost: r2(281 * f), reference_cost: r2(612 * f), total_savings: r2(1052 * f * f * 0.4 + 1052 * f * 0.6), home_kwh: r2(120 * f), home_cost: r2(38 * f), real_cost: r2(262 * f) });
  }
  return { log, homeDaily, daily };
}

/** For the checks written before 0.5.1 b4: every card of Settings open, as the page was then. */
const ALL_OPEN = `<script>new MutationObserver(() => { for (const b of document.querySelectorAll(".foldbody[hidden]")) b.hidden = false; for (const d of document.querySelectorAll("details#coverage:not([open])")) d.open = true; }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ["hidden", "open"] });</script>`;

export const LINK_CODE = "Zk3vQ9mT2xB7LwR4nYp8CdA1eHs6JfU0gO5iKaMbNqV";
export const DEVICE_TOKEN = "dev-token-for-tests";

export function startFake({ port = 0, ai = true, aiResult = null } = {}) {
  let db = seed();
  const calls = [];
  const station = { ai, aiResult, app: { url: "https://demo.ui.nabu.casa/car-costs", external: true }, perm: "edit", revoked: false, strictLinks: false, notify: [], limited: false, language: "it", currency: "EUR", awayPrice: null, root: FRONTEND, version: "0.5.0b6", control: false, hasCar: true };
  let vehicle = newVehicle();
  const panelState = () => ({ ...vehicle.car, can_control: true, activity: vehicle.activity.slice(0, 15),
    // 0.5.1: the car's integration not connected (station.carLink): no battery, no picture, and why
    ...(station.carLink ? { link: station.carLink, has_image: false, battery: { ...vehicle.car.battery, level: null, state: null, raw: null } } : { link: null }) });
  const usedLinks = new Set();
  const requests = new Map();   // id -> { id, name, code, status, delivered }
  let requestCount = 0;
  const newPhones = () => ({
    devices: [{ id: "d1", name: "iPhone Anna", label: "iPhone · Safari", permission: "edit", entries: ["car1"], activated_at: new Date().toISOString(), last_seen: new Date().toISOString() }],
    invites: [],
  });
  let phones = newPhones();
  const ws = (msg) => {
    const fail = (code) => ({ status: 400, body: { error: { code, message: code } } });
    const cars = station.noCars ? [] : [{ id: "car1", title: "Kodiaq iV" }, { id: "car2", title: "Octavia" }];
    const waiting = () => [...requests.values()].filter((r) => r.status === "pending").map((r) => ({ id: r.id, name: r.name, code: r.code, label: "iPhone · Safari", address: "192.168.1.20", created_at: new Date().toISOString(), expires_at: new Date(Date.now() + 540e3).toISOString() }));
    if (msg.type === "car_costs/phones") return { body: { ...phones, cars, app: station.app } };
    if (msg.type === "car_costs/requests") return { body: { requests: waiting(), cars, notify: station.notify, notify_options: ["mobile_app_anna"], log: [{ at: new Date().toISOString(), event: "created", name: "iPhone", address: "192.168.1.20" }] } };
    if (msg.type === "car_costs/request_decide") {
      const r = requests.get(msg.request_id);
      if (!r || r.status !== "pending") return fail("not_found");
      r.status = msg.approve ? "approved" : "rejected";
      calls.push({ ws: msg.type, msg });
      return { body: { requests: waiting(), cars, notify: station.notify, notify_options: [], log: [] } };
    }
    if (msg.type === "car_costs/request_notify") {
      station.notify = msg.services;
      calls.push({ ws: msg.type, msg });
      return { body: { requests: waiting(), cars, notify: station.notify, notify_options: ["mobile_app_anna"], log: [] } };
    }
    if (msg.type === "car_costs/phone_link") {
      if (!station.app.url) return fail("no_url");
      const invite = { id: `i${phones.invites.length + 1}`, name: msg.name, entries: msg.entries, permission: msg.permission, control: !!msg.control, expires_at: new Date(Date.now() + 864e5).toISOString(), replaces: msg.replaces || null };
      phones.invites.push(invite);
      calls.push({ ws: msg.type, msg });
      return { body: { link: `${station.app.url}#c=${LINK_CODE}`, external: station.app.external, expires_at: invite.expires_at, invite_id: invite.id } };
    }
    if (msg.type === "car_costs/phone_update") {
      const d = phones.devices.find((x) => x.id === msg.device_id);
      if (!d) return fail("not_found");
      for (const k of ["name", "permission", "entries", "control"]) if (k in msg) d[k] = msg[k];
      calls.push({ ws: msg.type, msg });
      return { body: phones };
    }
    if (msg.type === "car_costs/reset_home") {
      const gone = db.homeDaily.filter((d) => !msg.from_date || d.date >= msg.from_date);
      db.homeDaily = db.homeDaily.filter((d) => !gone.includes(d));
      calls.push({ ws: msg.type, msg });
      return { body: { kwh: r2(gone.reduce((a, d) => a + d.kwh, 0)), cost: r2(gone.reduce((a, d) => a + d.cost, 0)) } };
    }
    if (msg.type === "car_costs/refuel_alert") {  // 0.5.0rc9: Settings → Alerts (demo phones)
      station.alert = station.alert || { on: false, kind: "both", battery_pct: 20, tank_pct: 25, radius_km: 3, notify: [], grade: "e10", quiet: true, quiet_from: 22, quiet_to: 7 };
      const services = ["mobile_app_demo_anna", "mobile_app_demo_ben"];
      if (msg.changes) {
        Object.assign(station.alert, msg.changes);
        if (msg.changes.notify) station.alert.notify = msg.changes.notify.filter((s) => services.includes(s));
        calls.push({ ws: msg.type, msg });
      }
      // 0.5.1b2: only the kinds that suit the car (station.alertVehicle: phev, electric, combustion)
      const kinds = { electric: ["battery"], combustion: ["petrol", "diesel"] }[station.alertVehicle] || ["battery", "petrol", "both"];
      const proposed = { electric: "battery", combustion: "diesel" }[station.alertVehicle] || "both";
      if (!kinds.includes(station.alert.kind)) station.alert.kind = proposed;
      return { body: { ...station.alert, proposed, kinds, services, has_location: true } };
    }
    if (msg.type === "car_costs/keys" || msg.type === "car_costs/key_test" || msg.type === "car_costs/key_save") {  // 0.5.1 b4
      if (station.notAdmin) return fail("unauthorized");
      station.keys = station.keys || { openchargemap: null, tankerkoenig: null };
      const mask = (k) => (k ? `${k.slice(0, 4)}…${k.slice(-4)}` : "");
      const listing = () => [["openchargemap", "Open Charge Map", "charger", [], "https://openchargemap.org/site/profile/applications"], ["tankerkoenig", "Tankerkönig", "fuel", ["DE"], "https://creativecommons.tankerkoenig.de/"]].map(([id, name, kind, countries, page]) => ({
        id, name, kind, countries, page, has_key: !!station.keys[id], masked: mask(station.keys[id]),
        same_as: station.keys[id] && Object.entries(station.keys).find(([o, k]) => o !== id && k === station.keys[id])?.[0] || null,  // 0.5.1
        state: id === "openchargemap" && station.ocmBad ? "bad_key" : station.keys[id] ? "ok" : "needs_key", at: null,
      }));
      if (msg.type === "car_costs/keys") return { body: { keys: listing() } };
      if (/…|\.\.\./.test(msg.key || "")) { calls.push({ ws: msg.type, masked: true }); return fail("masked"); }  // 0.5.1: never saved
      if (msg.type === "car_costs/key_test") {
        const key = msg.key || station.keys[msg.source];
        if (!key) return fail("invalid");
        calls.push({ ws: msg.type, msg: { ...msg, key: mask(key) } });
        return { body: key.includes("bad") ? { ok: false, status: 403 } : { ok: true } };
      }
      station.keys[msg.source] = msg.key ? msg.key.trim() : null;
      if (msg.source === "openchargemap") station.ocmBad = false;  // tried again at once
      calls.push({ ws: msg.type, msg: { ...msg, key: mask(msg.key) } });
      return { body: { keys: listing() } };
    }
    if (msg.type === "car_costs/refresh_points") { calls.push({ ws: msg.type, msg }); return { body: { enabled: true, points: 2, prices: 2 } }; }
    if (msg.type === "car_costs/phone_remove") {
      if (msg.device_id) phones.devices = phones.devices.filter((x) => x.id !== msg.device_id);
      if (msg.invite_id) phones.invites = phones.invites.filter((x) => x.id !== msg.invite_id);
      calls.push({ ws: msg.type, msg });
      return { body: phones };
    }
    return fail("unknown_command");
  };

  const summary = () => {
    const refuels = db.log.filter((e) => e.kind === "refuel"), charges = db.log.filter((e) => e.kind === "charge");
    const fuelCost = r2(refuels.reduce((a, e) => a + e.total_cost, 0)), fuelL = r2(refuels.reduce((a, e) => a + e.liters, 0));
    const homeKwh = r2(db.homeDaily.reduce((a, d) => a + d.kwh, 0));
    const elCost = r2(charges.reduce((a, e) => a + e.total_cost, 0) + db.homeDaily.reduce((a, d) => a + d.cost, 0));
    return {
      days: 92, km_driven: 4860, fuel_liters: fuelL, fuel_cost: fuelCost, electricity_kwh: r2(charges.reduce((a, e) => a + e.kwh, 0) + homeKwh),
      electricity_cost: elCost, home_kwh: homeKwh, energy_cost: r2(fuelCost + elCost), cost_per_100km: 5.78, avg_fuel_consumption: 1.2,
      reference_cost: 612, reference_cost_per_100km: 12.59, energy_savings: 331, fixed_cost_savings: -29, total_savings: 1052,
      investment: 26000, amortization: 4.0, real_cost: r2(fuelCost + elCost - 34), fuel_used_l: r2(fuelL - 17), fuel_used_cost: r2(fuelCost - 31), electricity_used_kwh: 150, electricity_used_cost: r2(elCost - 3), fuel_basis: "level", electricity_basis: "level", fuel_since: iso(ago(60)), fuel_before_l: 12.8, fuel_before_km: 145, fuel_before_basis: "board", electricity_since: iso(ago(60)), electricity_before_kwh: 0, electricity_before_km: 145, electricity_before_basis: "none", fuel_board: 8.8, fuel_board_trips: false, tank_liters: 29.2, tank_value: 54.67, battery_kwh: 12.6, battery_value: 6.18, break_even_date: iso(new Date(new Date().getFullYear() + 6, 5, 1)), savings_per_month: 343, ev_share_pct: 71,
      ...(station.kmMeter || {}),   // 0.5 rc 3: the km measured from the car's readings
    };
  };
  // 0.5.0b7: the QR codes of charging stations, as charge_qr.py keeps and checks them
  const qrOptions = () => ({ propose_scan: true, notify_arrival: true, radius_m: 50, ...(db.qrOptions || {}) });
  const checkQr = (url, evse) => {
    let u;
    try { u = new URL(url); } catch { return { refused: "not_https", domain: null }; }
    if (u.protocol !== "https:" || u.username || u.password) return { refused: "not_https", domain: u.hostname || null };
    const domain = u.hostname.toLowerCase(), warn = [];
    if (!(domain === "m8mit.de" || domain.endsWith(".m8mit.de"))) warn.push("unknown_domain");
    const found = decodeURIComponent(url).toUpperCase().match(/[A-Z]{2}\*[A-Z0-9]{3}\*E[A-Z0-9]+(?:\*[A-Z0-9]+)*/)?.[0];
    if (!found) warn.push("no_id"); else if (!evse.some((e) => found.startsWith(e) || e.startsWith(found))) warn.push("other_station");
    const parts = found ? found.split("*") : [];
    return { refused: null, url, domain, known: !warn.includes("unknown_domain"), evse: found || null, point: parts.length >= 4 ? parts.at(-1) : null, short: shortCode(found), warn };
  };
  const saveQr = (data) => {
    const c = checkQr(data.url, data.evse || []);
    if (c.refused) return { status: "refused", reason: c.refused, domain: c.domain };
    db.qr ||= [];
    const same = db.qr.find((q) => q.station === data.station_id && !!q.point === !!c.point && plainId(q.evse) === plainId(c.evse));
    if (same && same.url === c.url) return { status: "saved", qr: completed(same), check: c, already: true };   // 0.5.0rc1
    const other = !!same && same.domain !== c.domain;
    if (!data.confirm && (c.warn.length || other)) return { status: "check", check: c, old_domain: other ? same.domain : null };
    const item = { id: same?.id || `q${db.qr.length + 1}abc`, station: data.station_id, name: data.station_name, operator: data.operator, address: data.address, lat: data.latitude, lon: data.longitude, evse: c.evse, point: c.point, short: c.short, url: c.url, domain: c.domain, warned: c.warn.length > 0, saved: new Date().toISOString() };
    db.qr = [...db.qr.filter((q) => q !== same), item];
    return { status: "saved", qr: item, check: c, already: false, replaced: !!same };   // 0.5 rc 2
  };
  const arrival = () => {
    if (station.pointStation) {   // 0.5.0b8: the usual point first, then the free ones; "which point?" while charging
      const qr = (db.qr || []).filter((q) => q.station === POINT_STATION.id);
      const points = withQr(POINT_STATION.points, qr);
      const usual = points.find((p) => p.evse === POINT_STATION.usual && p.qr);
      const offer = [...(usual ? [usual] : []), ...points.filter((p) => p !== usual && p.qr && p.fit && p.status === "free")].map((p) => p.evse);
      const ask = station.charging && qr.some((q) => !q.point) && !db.pointUsed;
      return { via: "car", since: new Date().toISOString(), metres: 18, station: { ...POINT_STATION, points, short: "Muster Beispielweg" }, qr, offer, ask_point: ask, propose_scan: qrOptions().propose_scan && !qr.length, options: qrOptions() };
    }
    if (!station.qrStation) return null;
    const qr = (db.qr || []).filter((q) => q.station === QR_STATION.id);
    return { via: "car", since: new Date().toISOString(), metres: 22, station: { ...QR_STATION, short: "Muster Beispielweg" }, qr, propose_scan: qrOptions().propose_scan && !qr.length, options: qrOptions() };
  };
  // 0.5.0b10: station.compare = "none" | "old_car" (default) | "reference"
  const withMode = (o) => {
    const mode = station.compare || "old_car";
    o.compare = mode;
    o.next_fixed = null; o.tco = null;
    if (mode === "none") {
      o.summary = { ...o.summary, total_savings: 0, energy_savings: 0, fixed_cost_savings: 0, reference_cost: 0, reference_cost_per_100km: 0, investment: 0, amortization: null, break_even_date: null, savings_per_month: null };
      o.payment = { ...o.payment, down_old: 0, balloon_old: 0, old_car: 0, down_own: o.payment.down, balloon_own: o.payment.balloon, own_out: o.payment.down + o.payment.paid_count * o.payment.amount };
      o.next_fixed = { kind: "insurance", date: iso(ago(-40)), amount: 480 };
      const energy = o.summary.energy_cost, fixed = 610, purchase = o.payment.own_out, total = r2(energy + fixed + purchase);
      o.tco = { energy, fixed, purchase, purchase_how: "plan", years: 8, total, per_month: r2(total / 92 * 30.44), per_km: r2(total / Math.max(1, o.summary.km_driven)) };
    }
    if (mode === "reference") {
      o.ref_name = "Diesel media";
      o.summary = { ...o.summary, investment: 0, amortization: null, break_even_date: null };
      o.payment = { ...o.payment, down_old: 0, balloon_old: 0, old_car: 0 };
    }
    return o;
  };
  const overview = () => withMode({
    config_entry_id: "car1", title: "Kodiaq iV", version: "0.5.0b6", sources: withHeld(station.ocmBad ? SOURCES.map((x) => (x.id === "openchargemap" ? { ...x, state: "bad_key", at: null } : x)) : SOURCES, station.tkHeld), coverage: COVERAGE, app: station.app, start_date: iso(ago(92)), ref_name: "VW Passat B8", ref_fuel: "diesel", ref_consumption: 5.8,
    electricity_price: 0.32, ref_fuel_price: 1.65, ev_consumption: 22, vehicle_type: "phev", currency: station.currency, away_price: station.awayPrice, language: station.language, has_repairs: false, has_depreciation: false, has_home_meter: true, has_car: station.hasCar, car_position: station.hasCar, ai_task_available: station.ai, pending_receipts: station.pending || [], doubles: station.doubles || [],
    last_station: db.log.filter((e) => e.kind === "refuel" && e.station).sort((a, b) => b.date.localeCompare(a.date))[0]?.station || null,
    cards: db.cards || [], usual_card: (db.cards || []).find((c) => c.default && !c.off)?.id || null, station_penalties: db.penalties || {},
    home_places: db.places || [], zones: [{ id: "zone.ufficio_demo", name: "Ufficio demo" }],
    charge_qr: (db.qr || []).map(completed), charge_qr_options: qrOptions(),
    summary: summary(), payment: { down: 7000, down_old: 4500, down_own: 2500, count: 36, paid_count: 2, amount: 350, first: iso(ago(61)), next: iso(ago(-29)), remaining_rates: 11900, balloon: 13400, balloon_old: 2500, balloon_own: 10900, balloon_date: "2029-12-28", balloon_paid: false, old_car: 7000, own_out: 3200, total: 33000, paid_total: 7700, progress_pct: 23.33, mismatch: {} }, entries: [...db.log].sort((a, b) => (b.date + b.created).localeCompare(a.date + a.created)),
  });
  const history = () => {
    const names = [], d = new Date(); d.setDate(1);
    for (let i = 3; i >= 0; i--) { const m = new Date(d.getFullYear(), d.getMonth() - i, 1); names.push(`${m.getFullYear()}-${String(m.getMonth() + 1).padStart(2, "0")}`); }
    const data = { [names[0]]: [20, 40, 30], [names[1]]: [47, 150, 138], [names[2]]: [73, 190, 210], [names[3]]: [30, 120, 90] };
    return {
      config_entry_id: "car1", investment: 26000, daily: db.daily, home_daily: db.homeDaily, km_days: station.kmDays || [],
      cards: (db.cards || []).map((c) => { const used = db.log.filter((e) => e.card === c.id); return { month: names[3], card: c.id, name: c.name, kwh: r2(used.reduce((a, e) => a + e.kwh, 0)), cost: r2(used.reduce((a, e) => a + e.total_cost, 0)), fee: c.monthly_fee || 0 }; }),
      months: names.map((m, i) => {
        const [e, ref, _] = [data[m][0] * 1.1, data[m][1], 0];
        const fuel = r2(e * 0.4), pub = r2(e * 0.35), home = r2(e * 0.25);
        return { month: m, fuel_cost: fuel, fuel_liters: r2(fuel / 1.75), public_cost: pub, public_kwh: r2(pub / 0.55), home_cost: home, home_kwh: r2(home / 0.32), energy_cost: r2(fuel + pub + home), real_cost: r2((fuel + pub + home) * 0.9), reference_cost: ref };
      }),
    };
  };

  const send = (res, status, body, type = "application/json") => {
    res.writeHead(status, { "Content-Type": type, "Cache-Control": "no-store" });
    res.end(typeof body === "string" || Buffer.isBuffer(body) ? body : JSON.stringify(body));
  };
  const readBody = (req) => new Promise((resolve) => { const c = []; req.on("data", (x) => c.push(x)); req.on("end", () => resolve(Buffer.concat(c))); });

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://x");
    let p = url.pathname;
    let phone = false;
    if (p === "/car-costs") { res.writeHead(302, { Location: `/car_costs_static/app/index.html${(() => { const q = new URLSearchParams(url.search); q.delete("c"); return q.size ? `?${q}` : ""; })()}` }); return res.end(); }
    if (p === "/__ws" && req.method === "POST") {
      const out = ws(JSON.parse((await readBody(req)).toString()));
      return send(res, out.status || 200, out.body);
    }
    if (p === "/__vehicle") return send(res, 200, { version: `${vehicle.version}/${vehicle.activity.length}`, state: panelState() });
    if (p === "/host") {   // stands in for Home Assistant's frontend: it mounts the panel and gives it `hass`
      const dark = url.searchParams.get("dark") === "1", narrow = url.searchParams.get("narrow") === "1", lang = url.searchParams.get("lang") || "it";
      return send(res, 200, `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><style>html,body{margin:0;background:${dark ? "#111" : "#fafafa"}}car-costs-panel{display:block}</style>
        <body><script type="module" src="/car_costs_static/panel.js"></script><script type="module">
        window.__menu = 0; document.addEventListener("hass-toggle-menu", () => window.__menu++);
        await customElements.whenDefined("car-costs-panel");
        const el = document.createElement("car-costs-panel");
        el.addEventListener("hass-toggle-menu", () => {});
        document.body.append(el); window.__panel = el;
        el.narrow = ${narrow};
        // the websocket of the panel: a subscription gets the car's state now and after every change
        window.__subs = { active: 0, opened: 0 };
        const connection = { subscribeMessage: async (callback, msg) => {
          let seen = null;
          const look = async () => { const j = await (await fetch("/__vehicle")).json(); if (j.version !== seen) { seen = j.version; callback(j.state); } };
          await look(); const timer = setInterval(look, 150); window.__subs.active++; window.__subs.opened++;
          return () => { clearInterval(timer); window.__subs.active--; };
        } };
        el.hass = { connection, language: "${lang}", themes: { darkMode: ${dark} }, user: { is_admin: ${station.notAdmin ? "false" : "true"} }, callWS: async (msg) => { const r = await fetch("/__ws", { method: "POST", body: JSON.stringify(msg) }); const j = await r.json(); if (!r.ok) throw j.error; return j; }, fetchWithAuth: (path, init = {}) => { window.__fetches = (window.__fetches || 0) + 1; return fetch(path, { ...init, headers: { ...(init.headers || {}), Authorization: "Bearer tok" } }); } };
        </script>`, "text/html");
    }
    if (p.startsWith("/auth/")) { calls.push({ path: p, action: "oauth" }); return send(res, 404, "not found", "text/plain"); }
    if (station.down && !p.startsWith("/__")) return send(res, 502, "Bad Gateway", "text/plain");   // Home Assistant is restarting
    if (p.startsWith("/car_costs_static/")) {
      const root = station.root;
      const file = path.join(root, p.slice("/car_costs_static/".length));
      if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return send(res, 404, "not found", "text/plain");
      // Like Home Assistant's static files: an old Last-Modified and no Cache-Control, which browsers
      // keep for days (heuristic freshness). Only the current index.html says no-cache.
      calls.push({ path: p, action: "static" });
      const headers = { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream", "Last-Modified": new Date(Date.now() - 30 * 864e5).toUTCString() };
      const text = /\.(html|js|css|json|webmanifest)$/.test(file);
      // the integration writes its version into its text files and says no-cache (app_files.py)
      if (root === FRONTEND && text && !p.includes("/vendor/")) headers["Cache-Control"] = "no-cache";
      res.writeHead(200, headers);
      let body = text ? fs.readFileSync(file, "utf8").replaceAll("__VERSION__", station.files || station.version) : fs.readFileSync(file);
      if (text && !station.realFolds && p.endsWith("/app/index.html")) body = body.replace("</body>", `${ALL_OPEN}</body>`);
      return res.end(body);
    }
    if (p.startsWith("/config/")) return send(res, 200, "<h1>Home Assistant</h1>", "text/html");
    if (p.startsWith("/api/car_costs/app/")) {
      const rest = p.slice("/api/car_costs/app/".length);
      if (rest === "version") return send(res, 200, { version: station.version, language: station.language });
      if (rest === "request" && req.method === "POST") {
        const body = JSON.parse((await readBody(req)).toString() || "{}");
        calls.push({ path: p, action: "request", name: body.name, auth: !!req.headers.authorization });
        if (station.limited) return send(res, 429, { error: "too_many", message: "too_many" });
        const r = { id: `REQ${++requestCount}-abcdefghijklmnop`, name: body.name, code: "4821", status: "pending", delivered: false };
        requests.set(r.id, r);
        return send(res, 201, { request_id: r.id, code: r.code, expires_in: 600 });
      }
      if (rest.startsWith("request/")) {
        const r = requests.get(rest.slice(8));
        if (!r) return send(res, 404, { error: "not_found", message: "not_found" });
        if (req.method === "DELETE") { requests.delete(r.id); calls.push({ path: p, action: "cancel" }); return send(res, 200, { status: "cancelled" }); }
        calls.push({ path: p, action: "poll" });
        if (r.status === "pending") return send(res, 200, { status: "pending", expires_in: 500 });
        requests.delete(r.id);   // the answer is given once
        if (r.status === "approved") return send(res, 200, { status: "approved", token: DEVICE_TOKEN, refresh_after: 2592000 });
        return send(res, 200, { status: r.status });
      }
      if (rest === "activate" && req.method === "POST") {
        const body = JSON.parse((await readBody(req)).toString() || "{}");
        calls.push({ path: p, action: "activate", code: body.token });
        if (body.token !== LINK_CODE || (station.strictLinks && usedLinks.has(body.token))) return send(res, 403, { error: "invite_invalid", message: "invite_invalid" });
        usedLinks.add(body.token);
        return send(res, 200, { token: DEVICE_TOKEN });
      }
      if (req.headers.authorization !== `Bearer ${DEVICE_TOKEN}` || station.revoked) return send(res, 401, { error: "unknown", message: "unknown" });
      if (rest === "me") return send(res, 200, { name: "iPhone Anna", language: station.language, permission: station.perm, control: station.control, cars: station.noCars ? [] : [{ config_entry_id: "car1", title: "Kodiaq iV" }] });
      if (rest === "vehicle") { calls.push({ path: p, action: "vehicle" }); return send(res, 200, { ...vehicle.car, can_control: station.control }); }
      if (rest === "vehicle/command" && req.method === "POST") {
        const body = JSON.parse((await readBody(req)).toString() || "{}");
        calls.push({ path: p, action: "command", body });
        if (!station.control) return send(res, 403, { error: "forbidden", message: "forbidden" });
        const out = command(vehicle, body, "iPhone Anna");
        return send(res, out.status, out.status === 200 ? out.body : { error: out.body.error, message: out.body.error });
      }
      if (rest.startsWith("vehicle/photo")) return send(res, 404, { error: "not_found", message: "not_found" });
      p = rest.startsWith("service/") ? `/api/services/car_costs/${rest.slice(8)}` : `/api/car_costs/${rest}`;
      phone = true;
    }
    if (p.startsWith("/api/")) {
      if (!phone && req.headers.authorization !== "Bearer tok") return send(res, 401, { message: "Unauthorized" });
      if (p === "/api/car_costs/cars") return send(res, 200, station.noCars ? [] : [{ config_entry_id: "car1", title: "Kodiaq iV" }]);
      if (p === "/api/car_costs/overview") return send(res, 200, station.hostile ? { ...overview(), title: station.hostile, ref_name: station.hostile } : overview());
      if (p === "/api/car_costs/qr_check") {   // 0.5 rc 2: Home Assistant asks the operator's page
        const id = url.searchParams.get("qr");
        calls.push({ path: p, action: "qr_check", qr: id });
        const known = (db.qr || []).some((q) => q.id === id);
        return send(res, 200, { known, status: known ? (station.qrGone ? 404 : 200) : null, gone: known && !!station.qrGone, suggest: station.live?.suggest?.[id] || null });
      }
      if (p === "/api/car_costs/point_live") {   // 0.5 rc 5: the QR's own page, as Home Assistant reads it
        const ids = (url.searchParams.get("qr") || "").split(",").filter(Boolean);
        calls.push({ path: p, action: "point_live", qr: ids });
        const changed = !!station.liveNext && station.live !== station.liveNext;
        if (station.liveNext) station.live = station.liveNext;
        const suggest = Object.fromEntries(ids.filter((id) => station.live?.suggest?.[id]).map((id) => [id, station.live.suggest[id]]));
        return send(res, 200, { enabled: true, changed, points: {}, suggest });
      }
      if (p === "/api/car_costs/arrival") { calls.push({ path: p, action: "arrival", query: url.search }); return send(res, 200, { arrival: arrival() }); }
      if (p === "/api/car_costs/history") return send(res, 200, history());
      if (p === "/api/car_costs/vehicle") return send(res, 200, panelState());
      if (p === "/api/car_costs/vehicle/command" && req.method === "POST") {
        const body = JSON.parse((await readBody(req)).toString() || "{}");
        calls.push({ path: p, action: "command", body });
        const out = command(vehicle, body, "Anna");
        return send(res, out.status, out.body);
      }
      if (p === "/api/car_costs/vehicle/image") return send(res, 200, PICTURE, "image/svg+xml");
      if (p.startsWith("/api/car_costs/vehicle/photo/")) {
        await readBody(req);
        vehicle.car.has_photo = req.method === "POST"; vehicle.car.image_version = `p${++vehicle.version}`;
        calls.push({ path: p, action: `photo ${req.method}` });
        return send(res, 200, { status: "ok" });
      }
      if (p === "/api/car_costs/places" && req.method === "POST") {
        const body = JSON.parse((await readBody(req)).toString() || "{}");
        calls.push({ path: p, action: "search", body });
        if (body.q.includes("rotto")) return send(res, 200, { places: [], failed: true });
        if (body.q.includes("nulla")) return send(res, 200, { places: [] });
        return send(res, 200, { places: [
          { name: "Borgo Esempio", detail: "00001, Regione Prova, Italia", lat: 44.9, lon: 8.9, country: "IT" },
          { name: "Via Inventata 3", detail: "Borgo Esempio, Italia", lat: 44.91, lon: 8.91, country: "IT" },
        ] });
      }
      if (p === "/api/car_costs/map") { calls.push({ path: p, action: "map", query: url.search }); return send(res, 200, mapData(url, db.log, station, db)); }
      if (p.startsWith("/api/car_costs/tile/")) { calls.push({ path: p, action: "tile" }); return send(res, 200, TILE, "image/png"); }
      if (p.startsWith("/api/car_costs/image/")) {
        const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="300" height="420"><rect width="300" height="420" fill="#fafafa"/><g font-family="monospace" font-size="15" fill="#222"><text x="20" y="40" font-size="20" font-weight="bold">ARAL Beispielhausen</text><text x="20" y="90">Super E10 ........ 38,21 L</text><text x="20" y="115">Preis/L ........... 1,767</text><text x="20" y="160" font-weight="bold">GESAMT EUR ........ 67,50</text><text x="20" y="200">Datum 25.11.2026</text></g></svg>`;
        return send(res, 200, svg, "image/svg+xml");
      }
      if (p.startsWith("/api/car_costs/receipt/") && req.method === "POST") {
        const pdf = (await readBody(req)).includes("%PDF-");
        const only = url.searchParams.get("read") === "0";
        const again = url.searchParams.get("again"), discard = url.searchParams.get("discard");
        if (discard) { station.pending = []; calls.push({ path: p, discard }); return send(res, 200, { status: "ok" }); }
        calls.push({ path: p, read: !only, again, once: url.searchParams.get("once") === "1" });
        if (only && pdf) return send(res, 422, { message: "Un PDF viene letto ma non conservato: allega una foto.", code: "pdf_not_kept" });
        if (only) return send(res, 200, { image: "media-source://media_source/local/car_costs/photo.jpg" });
        await new Promise((r) => setTimeout(r, 900));
        if (!station.ai) return send(res, 422, { error: "AI Task is not set up. Add an AI integration", code: "no_ai", image: "media-source://media_source/local/car_costs/x.jpg" });
        if (station.busy > 0) {
          station.busy--;
          const image = "media-source://media_source/local/car_costs/busy.jpg";
          station.pending = [{ image, at: new Date().toISOString() }];
          return send(res, 422, { error: "Il servizio che legge gli scontrini è occupato. Riprova tra qualche minuto.", code: "ai_busy", retry: true, provider: "Google", image });
        }
        const result = station.aiResult || { kind: "refuel", liters: 38.21, total_cost: 67.5, price_per_unit: 1.767, date: iso(new Date()), station: "Aral Beispielhausen", fuel: "Super E10", image: "media-source://media_source/local/car_costs/x.jpg", complete: true };
        if (pdf) {   // as Home Assistant: read once, never kept; a receipt already there is said (0.5 rc 2)
          const read = { ...result, image: null, ...(result.kind === "charge" ? { receipt_read: "pdf" } : {}) };
          const known = read.receipt_no && db.log.find((e) => e.kind === read.kind && String(e.receipt_no || "").toUpperCase() === read.receipt_no.toUpperCase());
          if (known) read.duplicate = { id: known.id, date: known.date, station: known.station, time_start: known.time_start || null };
          return send(res, 200, { result: read, added: null });
        }
        return send(res, 200, { result, added: null });
      }
      const m = p.match(/^\/api\/services\/car_costs\/(\w+)$/);
      if (m && req.method === "POST") {
        const data = JSON.parse((await readBody(req)).toString() || "{}");
        calls.push({ service: m[1], data });
        if (m[1] === "save_charge_qr") return send(res, 200, { changed_states: [], service_response: saveQr(data) });
        if (m[1] === "set_charge_qr_options") { db.qrOptions = { ...(db.qrOptions || {}), ...Object.fromEntries(Object.entries(data).filter(([k]) => k !== "config_entry_id")) }; return send(res, 200, { changed_states: [], service_response: { options: qrOptions() } }); }
        if (m[1] === "set_point_plug") {   // 0.5.0rc4
          db.plugs = { ...(db.plugs || {}), [plainId(data.evse)]: data.plug };
          if (data.seen) db.plugSeen = [...(db.plugSeen || []), data.seen];
          return send(res, 200, { changed_states: [], service_response: { point: { evse: data.evse, plug: data.plug, seen: db.plugSeen || [] } } });
        }
        if (m[1] === "set_charge_point") { db.pointUsed = data; return send(res, 200, { changed_states: [], service_response: { point: { evse: data.evse, short: shortCode(data.evse) } } }); }
        if (m[1] === "remove_charge_qr") { db.qr = (db.qr || []).filter((q) => q.id !== data.qr_id); return send(res, 200, []); }
        if (m[1] === "settle_double") {
          if (data.merge) db.log = db.log.filter((x) => x.id !== data.entry_id);
          station.doubles = null;
        } else if ((m[1] === "add_refuel" || m[1] === "add_charge") && data.replace) {
          const e = db.log.find((x) => x.id === data.replace);
          const { replace, config_entry_id, ...rest } = data; Object.assign(e, rest, { source: "manual" }); delete e.confirm; delete e.unpriced;
        } else if (m[1] === "add_charge" && data.receipt_no && db.log.some((e) => String(e.receipt_no || "").toUpperCase() === data.receipt_no.toUpperCase())) {
          return send(res, 400, { message: "Questa ricevuta è già registrata." });
        } else if (m[1] === "add_refuel" || m[1] === "add_charge") {
          const kind = m[1] === "add_refuel" ? "refuel" : "charge";
          const card = (db.cards || []).find((c) => c.id === data.card);
          const total = data.total_cost ?? r2(data.kwh * (card ? card[`${data.card_network === "own" ? "price" : "roaming"}_${data.current}`] : 0.32));
          db.log.push({ id: `n${db.log.length + 1}`, kind, date: data.date, created: new Date().toISOString(), liters: data.liters, kwh: data.kwh, total_cost: total, location: data.location, icon: data.icon, station: data.station || null, odometer: data.odometer || null, note: data.note || null, source: "manual", image: data.image || null, has_image: !!data.image, latitude: data.latitude, longitude: data.longitude, ...Object.fromEntries(["time_start", "time_end", "evse_id", "receipt_no", "receipt_read"].filter((k) => data[k]).map((k) => [k, data[k]])), ...(card ? { card: card.id, card_name: card.name, card_network: data.card_network, current: data.current, card_cost: data.total_cost == null } : {}) });
        } else if (m[1] === "set_charge_card") {
          const { config_entry_id, card_id, ...fields } = data;
          db.cards ||= [];
          let card = db.cards.find((c) => c.id === card_id);
          if (!card) db.cards.push((card = { id: `c${db.cards.length + 1}` }));
          Object.assign(card, Object.fromEntries(Object.entries(fields).filter(([, v]) => v !== null)));
          if (fields.active !== undefined) { card.off = fields.active ? undefined : iso(new Date()); delete card.active; if (card.off) delete card.default; }
          return send(res, 200, { changed_states: [], service_response: { card } });
        } else if (m[1] === "set_home_place") {
          db.places ||= [];
          let place = db.places.find((x) => x.id === data.place_id);
          if (!place) db.places.push((place = { id: `p${db.places.length + 1}` }));
          Object.assign(place, { name: data.name, price: data.price });
          return send(res, 200, { changed_states: [], service_response: { place } });
        } else if (m[1] === "delete_home_place") db.places = db.places.filter((x) => x.id !== data.place_id);
        else if (m[1] === "delete_charge_card") db.cards = db.cards.filter((c) => c.id !== data.card_id);
        else if (m[1] === "set_station_penalty") (db.penalties ||= {})[data.station.toLowerCase()] = { name: data.station, per_min: data.penalty_per_min, grace_min: data.grace_min };
        else if (m[1] === "update_entry") {
          const e = db.log.find((x) => x.id === data.entry_id);
          if (!e) return send(res, 400, { message: "Car Costs: log entry not found." });
          const { entry_id, config_entry_id, ...rest } = data; Object.assign(e, rest); delete e.confirm;
          if ("latitude" in rest) delete e.place_guess;
          if (rest.station) delete e.ask_station;
          if ("image" in data) e.has_image = !!data.image;
        } else if (m[1] === "delete_entry") db.log = db.log.filter((x) => x.id !== data.entry_id);
        return send(res, 200, []);
      }
      return send(res, 404, { message: "not found" });
    }
    send(res, 404, "not found", "text/plain");
  });
  return new Promise((resolve) => server.listen(port, "127.0.0.1", () => {
    resolve({ url: `http://127.0.0.1:${server.address().port}`, calls, station, decide: (status) => { for (const r of requests.values()) if (r.status === "pending") r.status = status; }, addUnknown: () => { station.own = true; db.log.push({ id: "a0f1e2d3c4", kind: "charge", date: iso(new Date()), created: new Date().toISOString(), kwh: 10, total_cost: 4.6, location: "public", station: null, odometer: null, note: null, source: "auto", priced: true, ask_station: true, compare: { name: "ADAC e-Charge", total: 7.5, diff: 2.9 }, image: null, has_image: false, latitude: 51.6222, longitude: 10.6605 }); }, addUnpriced: () => db.log.push({ id: "b6b6b6b6b6b6", kind: "charge", date: iso(new Date()), created: new Date().toISOString(), started_at: new Date(Date.now() - 3600e3).toISOString(), ended_at: new Date(Date.now() - 600e3).toISOString(), kwh: 2.41, total_cost: 0, unpriced: true, estimated: true, soc: [64, 75], location: "public", station: null, odometer: null, note: null, source: "auto", confirm: true, image: null, has_image: false }), addDouble: () => { const today = iso(new Date()); db.log.push({ id: "b6b6b6b6b6b6", kind: "charge", date: today, created: new Date().toISOString(), kwh: 15.4, total_cost: 6.35, location: "public", source: "auto", image: null, has_image: false }, { id: "b6000000000a", kind: "charge", date: today, created: new Date().toISOString(), kwh: 13.1, total_cost: 6.4, location: "public", station: "Hofladen Erfunden", source: "receipt", image: null, has_image: false }); station.doubles = [{ auto: "b6b6b6b6b6b6", other: "b6000000000a", reason: "same_day", kind: "charge", date: today, amount: 15.4, cost: 6.35, other_date: today, other_amount: 13.1, other_cost: 6.4, other_station: "Hofladen Erfunden" }]; }, addConfirm: () => db.log.push({ id: "a0f1e2d3c4", kind: "charge", date: iso(new Date()), created: new Date().toISOString(), kwh: 12.4, total_cost: 6.82, location: "public", station: null, odometer: null, note: null, source: "auto", confirm: true, image: null, has_image: false }), hostile: (name) => { station.hostile = name; db.log.forEach((e, i) => { if (i % 2) e.station = name; else e.note = name; }); db.cards = [{ id: "c1", name, network: "own", price_ac: 0.4, price_dc: 0.5, default: true }]; db.log.filter((e) => e.kind === "charge").slice(0, 2).forEach((e) => { e.card = "c1"; }); }, entry: (id) => db.log.find((e) => e.id === id), addQr: (q) => { db.qr = [...(db.qr || []), q]; }, addEntry: (e) => db.log.push(e), vehicle: () => vehicle, reset: () => { db = seed(); vehicle = newVehicle(); station.control = false; station.hasCar = true; phones = newPhones(); station.app = { url: "https://demo.ui.nabu.casa/car-costs", external: true }; usedLinks.clear(); requests.clear(); station.notify = []; station.limited = false; station.root = FRONTEND; station.version = "0.5.0b6"; station.hostile = null; station.files = null; station.italy = false; station.down = false; station.unplaced = false; calls.length = 0; station.perm = "edit"; station.revoked = false; station.strictLinks = false; station.ai = true; station.aiResult = null; station.busy = 0; station.pending = []; station.doubles = null; station.own = false; station.noCars = false; station.language = "it"; station.currency = "EUR"; station.awayPrice = null; station.chargersDown = false; station.osmDown = false; station.qrStation = false; station.pointStation = false; station.charging = false; station.compare = null; station.namedStation = false; station.qrGone = false; station.kmMeter = null; station.kmDays = null; station.alert = null; station.alertVehicle = null; station.plugRules = false; station.plugCheck = null; station.live = null; station.liveNext = null; station.keys = null; station.notAdmin = false; station.realFolds = false; station.ocmBad = false; station.slowOsm = null; station.carLink = null; }, close: () => new Promise((r) => server.close(r)) });
  }));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const s = await startFake({ port: Number(process.env.PORT || 8123), ai: process.env.AI !== "0" });
  console.log(`Fake Home Assistant: ${s.url}/car-costs`);
}
