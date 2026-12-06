/* The charge points of a station, in its bubble and its sheet on the map.
 *
 * Two groups: ⚡ DC (fast) and 🔌 AC, DC first when the car takes it. Each point with the code on
 * its sticker ("CS0002 · 01"), its plug, its power and what the car gets of it ("per te 11 kW"),
 * whether it is free, its price (public, what I paid there last, my cards) and its QR: "⚡ Start
 * and pay" when it is saved, "📷 Scan QR" when not. Home Assistant puts them in order (points.py). */

import { t, num, symbol, shortDate, clockLabel, isoDay } from "./i18n.js?v=__VERSION__";
import { esc } from "./ui.js?v=__VERSION__";
import { payLink, openScanner, scanTarget, qrMenu, setPlug, plugName } from "./qr.js?v=__VERSION__";
import { freshStation, showStation } from "./map.js?v=__VERSION__";

const STATE = { free: "🟢", charging: "🔵", busy: "🔴", down: "⚫" };
/** An ID as points are compared: no spaces, "*1" and "*01" the same (as points.py). */
const plain = (id) => {
  const parts = String(id || "").toUpperCase().replace(/[\s-]/g, "").split("*").filter(Boolean);
  if (parts.length >= 4 && /^\d+$/.test(parts.at(-1))) parts[parts.length - 1] = String(Number(parts.at(-1)));
  return parts.join("*");
};
export const samePoint = (a, b) => !!a && !!b && plain(a) === plain(b);
const euro = (p, currency = "EUR") => `${num(p, 2)} ${!currency || currency === "EUR" ? "€" : currency}`;

/** "Last time: CS0002 · 01 on 03/12, 0.49 €/kWh" */
export function lastLine(item) {
  const l = item.last;
  if (!l) return "";
  return t("pt_last", { point: l.short || "", date: shortDate(l.date), price: l.price != null ? `${num(l.price, 2)} ${symbol()}/kWh` : "–" });
}

/** The price of one point: public, mine there, the best of my cards for its current. */
function prices(item, p, compact) {
  const pub = p.price ?? item.price;
  const list = [pub != null ? `${euro(pub, item.currency)}/kWh${p.extra_fees || item.extra_fees ? " +" : ""}` : ""];
  if (compact) return list.filter(Boolean);
  if (p.mine?.price != null) list.push(`💶 ${num(p.mine.price, 2)} (${shortDate(p.mine.date)})`);
  const current = p.dc ? "dc" : "ac";
  const card = (item.cards || []).filter((o) => o[current] != null).sort((a, b) => a[current] - b[current])[0];
  if (card) list.push(`💳 ${card.name} ${num(card[current], 2)}`);
  return list.filter(Boolean);
}

function row(item, p, { compact, write, highlight }) {
  const kw = p.kw ? `${num(p.kw, 0)} kW` : "";
  const mine = p.fit && p.kw_car != null && p.kw_car !== p.kw ? t("pt_for_you", { kw: num(p.kw_car, 0) }) : "";
  const plug = p.plug_sure === false ? t("pt_plug_confirm") : p.plug && p.plug !== "?" ? p.plug : t("pt_plug_unknown");
  const power = [plug, kw && mine ? `${kw} (${mine})` : kw || mine].filter(Boolean).join(" · ");
  // 0.5 rc 5: the state the QR's own page said, since when
  const now = p.live?.state || p.status;
  const since = p.live?.since ? (isoDay(new Date(p.live.since)) === isoDay(new Date()) ? t("pt_since_time", { time: clockLabel(p.live.since) }) : t("pt_since_day", { date: shortDate(isoDay(new Date(p.live.since))) })) : "";
  const state = now ? [`${STATE[now]} ${t(`pt_${now}`)}`, since].filter(Boolean).join(" ") : `⚪ ${t("pt_unknown")}`;
  const facts = [state, ...prices(item, p, compact)].join(" · ");
  const qr = p.qr ? `<span class="qrbadge ok">QR ✓</span>` : `<span class="qrbadge">QR –</span>`;
  const more = p.evse && write && !compact ? `<button type="button" class="btn ghost small pmore" data-qr-more="${esc(p.qr?.id || "")}" data-more-point="${esc(p.evse)}" aria-haspopup="menu" aria-expanded="false" aria-label="${esc(t("qr_more"))}">⋯</button>` : "";
  const action = p.qr ? payLink(p.qr, { station: item, point: p.evse, small: true }) + more
    : write && !item.own ? `<button type="button" class="btn ghost small" data-scan-point="${esc(p.evse || "")}">📷 ${esc(t("pt_scan"))}</button>${more}` : more;
  // 0.5 rc 4: a charge there was DC, the point is marked AC: asked
  const c = p.plug_check;
  const check = c && write && !compact ? `<div class="pcheck" data-check="${esc(p.evse)}" data-entry="${esc(c.entry || "")}"><span>${esc(c.kw ? t("plug_check_kw", { kw: num(c.kw, 0) }) : t("plug_check_dc"))}</span>
      <div class="pickbtns"><button type="button" class="btn small" data-check-yes>${esc(t("plug_check_yes"))}</button><button type="button" class="btn ghost small" data-check-no data-plug="${esc(p.plug && p.plug !== "?" ? p.plug : "Type 2")}">${esc(t("plug_check_no"))}</button></div></div>` : "";
  const from = p.from_receipt || p.code_from === "receipt" ? t("pt_from_receipt") : p.from_qr || p.code_from === "qr" ? t("pt_from_qr") : p.code_from === "guess" ? t("pt_code_guess") : "";
  const notes = [p.minutes ? t("pt_minutes", { min: p.minutes }) : "", p.fit === false ? t("pt_unfit") : "", compact ? "" : from].filter(Boolean);
  const lit = samePoint(highlight, p.evse) ? " hl" : "";
  return `<div class="prow ${p.fit === false ? "unfit" : ""} ${p.status || "unknown"}${p.qr ? " hasqr" : ""}${lit}" data-point="${esc(p.evse || "")}">
    <div class="pcode">${esc(p.short || t("pt_point"))}</div>
    <div class="pinfo"><div class="t">${esc(power)}</div><div class="d">${esc(facts)} ${qr}</div>${notes.map((n) => `<div class="d eta">${esc(n)}</div>`).join("")}</div>
    ${action ? `<div class="pact">${action}</div>` : ""}${check}</div>`;
}

const duration = (m) => (m >= 60 ? `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}` : `${m} min`);

/** 0.5 rc 5: "AC 0,35 €/kWh · DC 0,49 €/kWh – in AC risparmi 29 % (per la tua auto max 11 kW)",
 * and the time to 80 % with each. */
function compareHtml(item) {
  const c = item.compare;
  if (!c?.ac || !c?.dc) return "";
  const price = (x) => `${num(x.price, 2)} ${symbol()}/kWh`;
  const head = c.cheaper
    ? t("pt_compare", { ac: price(c.ac), dc: price(c.dc), current: c.cheaper.toUpperCase(), pct: c.save, kw: num(c.car_ac, 0) })
    : t("pt_compare_same", { ac: price(c.ac), dc: price(c.dc) });
  const times = c.ac.minutes && c.dc.minutes ? t("pt_compare_times", { ac: duration(c.ac.minutes), dc: duration(c.dc.minutes) }) : "";
  return `<div class="pcompare" id="pt-compare"><b>${esc(head)}</b>${times ? `<span>${esc(times)}</span>` : ""}</div>`;
}

/** The points in their two groups; "" for a station whose points are not known. */
export function pointsHtml(item, { compact = false, write = false, highlight = null } = {}) {
  const list = item.points || [];
  if (!list.length) return "";
  // 0.5 rc 4: a point whose plug is not certain is in its own group, "to be confirmed"
  const sure = list.filter((p) => p.plug_sure !== false), unsure = list.filter((p) => p.plug_sure === false);
  const dc = sure.filter((p) => p.dc), ac = sure.filter((p) => !p.dc);
  const groups = [...((sure[0] || {}).dc ? [["dc", dc], ["ac", ac]] : [["ac", ac], ["dc", dc]]), ["unsure", unsure]];
  const last = lastLine(item);
  const withQr = list.filter((p) => p.qr).length;
  const count = withQr ? `<p class="pqrcount" id="pt-qr-count">✓ ${esc(t("pt_qr_count", { n: withQr, m: list.length }))}</p>` : "";
  const checked = list.map((p) => p.live?.checked).filter(Boolean).sort().at(-1);
  const live = checked && !compact ? `<p class="plive" id="pt-live">🔄 ${esc(t("pt_live_at", { time: clockLabel(checked) }))}</p>` : "";
  return `<div class="points ${compact ? "compact" : ""}">${count}${compact ? "" : compareHtml(item)}${live}${last ? `<p class="plast">🕘 ${esc(last)}</p>` : ""}${groups.filter(([, g]) => g.length).map(([k, g]) => `<div class="pgroup" data-group="${k}">
    <div class="lbl">${k === "dc" ? `⚡ ${esc(t("pt_dc"))}` : k === "ac" ? `🔌 ${esc(t("pt_ac"))}` : `❔ ${esc(t("pt_unsure"))}`}</div>${g.map((p) => row(item, p, { compact, write, highlight })).join("")}</div>`).join("")}</div>`;
}

/** The buttons of the points: "📷 Scan QR" opens the camera for that station; "⋯" of a point with
 * its QR: "📷 Scan again" and "Remove QR" (0.5 rc 2), as in the settings. */
export function wirePoints(node, item, close = () => {}) {
  node.querySelectorAll("[data-scan-point]").forEach((b) => {
    b.onclick = () => { close(); openScanner(scanTarget(item)); };
  });
  const changed = async (evse, plug, seen = null) => {
    if (!(await setPlug(evse, plug, seen))) return;
    close();
    showStation(await freshStation(item), evse);
  };
  node.querySelectorAll("[data-qr-more]").forEach((b) => {
    b.onclick = (ev) => {
      ev.stopPropagation();
      const row = b.closest(".prow");
      const open = row.querySelector(".pmenu");
      node.querySelectorAll(".pmenu").forEach((m) => m.remove());
      node.querySelectorAll("[data-qr-more]").forEach((x) => x.setAttribute("aria-expanded", "false"));
      if (open) return;
      b.setAttribute("aria-expanded", "true");
      const qr = b.dataset.qrMore;
      row.insertAdjacentHTML("beforeend", `<div class="pmenu" role="menu"><button type="button" role="menuitem" class="btn ghost small" data-plug-change>🔌 ${esc(t("plug_change"))}</button>
        ${qr ? `<button type="button" role="menuitem" class="btn ghost small" data-qr-again-at>📷 ${esc(t("qr_scan_again"))}</button>
        <button type="button" role="menuitem" class="btn danger small" data-qr-remove-at>${esc(t("qr_remove_qr"))}</button>` : ""}</div>`);
      if (qr) {
        row.querySelector("[data-qr-again-at]").onclick = () => qrMenu(item, qr, "again", close);
        row.querySelector("[data-qr-remove-at]").onclick = () => qrMenu(item, qr, "remove", close);
      }
      row.querySelector("[data-plug-change]").onclick = (e2) => {
        e2.stopPropagation();
        const menu = row.querySelector(".pmenu");
        menu.innerHTML = `<b class="pmenu-t">${esc(t("plug_change"))}</b>${["CCS", "Type 2", "CHAdeMO"].map((plug) => `<button type="button" role="menuitem" class="btn ghost small" data-plug-to="${esc(plug)}">${esc(plugName(plug))}</button>`).join("")}`;
        menu.onclick = (e3) => {
          const to = e3.target.closest("[data-plug-to]");
          if (to) changed(b.dataset.morePoint, to.dataset.plugTo);
        };
      };
    };
  });
  node.querySelectorAll(".pcheck").forEach((box) => {
    const evse = box.dataset.check, seen = box.dataset.entry || null;
    box.querySelector("[data-check-yes]").onclick = () => changed(evse, "CCS", seen);
    box.querySelector("[data-check-no]").onclick = (e) => changed(evse, e.currentTarget.dataset.plug, seen);
  });
}
