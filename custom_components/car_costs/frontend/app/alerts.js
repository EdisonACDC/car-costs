// Settings → Alerts, the notice of a cheap refuel or charge near the car (off by default).
// Administrators in the Home Assistant panel; saved at each change (refuel_alert.py).
import * as auth from "./auth.js?v=__VERSION__";
import { t, num } from "./i18n.js?v=__VERSION__";
import { $, esc, toast, errorText } from "./ui.js?v=__VERSION__";

let entry = "";
let saving = null;

/** The empty box, filled by mountAlerts once the settings are read. */
export const alertsBox = () => (auth.EMBEDDED && auth.isAdmin() ? `<section class="group glass" id="alerts"></section>` : "");

const phone = (s) => s.replace(/^mobile_app_/, "").replace(/_/g, " ");

function html(o) {
  // 0.5.1 b2: only the kinds that suit the car; none to choose for an electric car
  const kinds = o.kinds || ["battery", "petrol", "both", "diesel"];
  const battery = o.kind === "battery" || o.kind === "both";
  const tank = o.kind !== "battery";
  const pills = (id, label, list, now, name) => `<div class="choicerow"><span class="k" id="${id}-l">${esc(label)}</span>
    <div class="segpills" role="radiogroup" aria-labelledby="${id}-l" id="${id}">${list.map((v) => `<button type="button" role="radio" aria-checked="${v === now}" class="${v === now ? "on" : ""}" data-${id}="${v}">${esc(name(v))}</button>`).join("")}</div></div>`;
  const sw = (id, on, label) => `<div class="row"><label class="k" for="${id}">${esc(label)}</label><label class="switch"><input type="checkbox" id="${id}" ${on ? "checked" : ""}></label></div>`;
  const pct = (id, label, value) => `<div class="row"><label class="k" for="${id}">${esc(label)}</label><span class="vv"><input type="range" id="${id}" min="5" max="90" step="1" value="${value}"> <b id="${id}-v">${value} %</b></span></div>`;
  const phones = o.services.length
    ? o.services.map((s) => `<label class="row"><span class="k">📱 ${esc(phone(s))}</span><input type="checkbox" data-alnotify="${esc(s)}" ${o.notify.includes(s) ? "checked" : ""}></label>`).join("")
    : `<div class="footnote">${esc(t("al_no_phones"))}</div>`;
  const hours = Array.from({ length: 24 }, (_, h) => h);
  const hourSel = (id, value, title) => `<select id="${id}" data-title="${esc(title)}">${hours.map((h) => `<option value="${h}" ${h === value ? "selected" : ""}>${String(h).padStart(2, "0")}:00</option>`).join("")}</select>`;
  return `<h3>${esc(t("al_title"))}</h3>
    ${sw("al-on", o.on, t("al_on"))}
    <div class="footnote">${esc(t("al_text"))}</div>
    ${o.on ? `
    ${kinds.length > 1 ? pills("alkind", t("al_kind"), kinds, o.kind, (k) => t(`al_kind_${k}`)) : ""}
    ${kinds.length > 1 && o.kind !== o.proposed && kinds.includes(o.proposed) ? `<div class="footnote">${esc(t("al_proposed", { kind: t(`al_kind_${o.proposed}`) }))}</div>` : ""}
    ${battery ? pct("al-bat", t("al_battery"), o.battery_pct) : ""}
    ${tank ? pct("al-tank", t("al_tank"), o.tank_pct) : ""}
    ${tank && o.kind !== "diesel" ? pills("algrade", t("al_grade"), ["e10", "e5"], o.grade, (g) => `Super ${g.toUpperCase()}`) : ""}
    <div class="row"><label class="k" for="al-radius">${esc(t("al_radius"))}</label><span class="vv"><input type="range" id="al-radius" min="1" max="10" step="1" value="${Math.round(o.radius_km)}"> <b id="al-radius-v">${num(o.radius_km, 0)} km</b></span></div>
    <div class="footnote">${esc(t("al_notify"))}</div>
    ${phones}
    ${sw("al-quiet", o.quiet, t("al_quiet"))}
    ${o.quiet ? `<div class="row"><span class="k">${esc(t("al_quiet_hours"))}</span><span class="vv">${hourSel("al-qfrom", o.quiet_from, t("al_quiet_from"))} – ${hourSel("al-qto", o.quiet_to, t("al_quiet_to"))}</span></div>` : ""}` : ""}
    <div class="footnote" id="al-note">${esc(t(o.has_location ? "al_note" : "al_no_location"))}</div>`;
}

async function save(changes) {
  const box = $("#alerts");
  try {
    const o = await auth.callWS({ type: "car_costs/refuel_alert", config_entry_id: entry, changes });
    if (box) { box.innerHTML = html(o); wire(box); }
  } catch (e) { toast(t("save_error", { msg: errorText(e?.message || e?.code || "") })); }
}

function wire(box) {
  const later = (changes) => { clearTimeout(saving); saving = setTimeout(() => save(changes), 350); };
  box.onchange = (e) => {
    const el = e.target;
    if (el.id === "al-on") return save({ on: el.checked });
    if (el.id === "al-quiet") return save({ quiet: el.checked });
    if (el.id === "al-bat") return later({ battery_pct: Number(el.value) });
    if (el.id === "al-tank") return later({ tank_pct: Number(el.value) });
    if (el.id === "al-radius") return later({ radius_km: Number(el.value) });
    if (el.id === "al-qfrom") return save({ quiet_from: Number(el.value) });
    if (el.id === "al-qto") return save({ quiet_to: Number(el.value) });
    if (el.dataset.alnotify) return save({ notify: [...box.querySelectorAll("[data-alnotify]:checked")].map((c) => c.dataset.alnotify) });
  };
  box.onclick = (e) => {
    const pill = e.target.closest("[data-alkind], [data-algrade]");
    if (!pill || pill.classList.contains("on")) return;
    if (pill.dataset.alkind) return save({ kind: pill.dataset.alkind });
    return save({ grade: pill.dataset.algrade });
  };
  box.oninput = (e) => {
    const el = e.target, shown = $(`#${el.id}-v`);
    if (shown) shown.textContent = el.id === "al-radius" ? `${el.value} km` : `${el.value} %`;
  };
}

/** Reads the settings and fills the box (Settings tab). */
export async function mountAlerts(configEntry) {
  const box = $("#alerts");
  if (!box) return;
  entry = configEntry;
  try {
    const o = await auth.callWS({ type: "car_costs/refuel_alert", config_entry_id: entry });
    box.innerHTML = html(o);
    wire(box);
  } catch { box.remove(); }
}
