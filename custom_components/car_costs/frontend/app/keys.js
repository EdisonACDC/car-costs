// Settings → Keys and sources (051b4): the optional keys of the map, typed or pasted here,
// tried, saved and removed without opening the integration's options or restarting.
// Administrators in the Home Assistant panel only; a key never comes back whole (e82f…3097).
import * as auth from "./auth.js?v=__VERSION__";
import { t } from "./i18n.js?v=__VERSION__";
import { $, esc, toast, buzz, confirmDialog, errorText } from "./ui.js?v=__VERSION__";

let entry = "";
let after = () => {};
let list = [];
const drafts = {};   // what is typed, kept while the page is drawn again
const said = {};     // the last answer of "Test" / "Save", per source

/** The empty box, filled by mountKeys (only administrators get it). */
export const keysBox = () => (auth.EMBEDDED && auth.isAdmin() ? `<section class="group glass" id="keys-edit"></section>` : "");

/** 051: the clipboard can be read only in a secure context (https, localhost): Home
 * Assistant opened as http://homeassistant.local:8123 is not one, "Paste" would do nothing. */
const canPaste = () => !!(window.isSecureContext && navigator.clipboard?.readText);
/** What the app shows of a saved key (e82f…3097) is never a key. */
const masked = (text, k) => /…|\.\.\./.test(text) || (!!k?.masked && text === k.masked);

const where = (k) => `${k.countries?.length ? k.countries.join(", ") : t("src_everywhere")} · ${t(k.kind === "fuel" ? "map_fuel" : "map_chargers")}`;
const stateOf = (k) => (k.state === "bad_key" ? t("src_state_bad_key") : k.has_key ? t("k_saved_as", { key: k.masked }) : t("cov_key_none"));

/** The same key saved for two services: the test says which one it belongs to. */
function twin(k) {
  if (!k.same_as) return "";
  if (k.tested === "ok") return `<div class="keywarn ok" role="status">✅ ${esc(t("k_works"))}</div>`;
  const text = k.tested === "refused" ? t("k_invalid") : t("k_same", { other: list.find((o) => o.id === k.same_as)?.name || k.same_as });
  return `<div class="keywarn" role="alert">⚠️ ${esc(text)}</div>`;
}

/** Tries the twins not tried yet, so each says whether the key is its own. */
async function testTwins() {
  for (const k of list.filter((x) => x.same_as && !x.tested)) {
    try { await auth.callWS({ type: "car_costs/key_test", config_entry_id: entry, source: k.id }); } catch { return; }
  }
  list = (await auth.callWS({ type: "car_costs/keys", config_entry_id: entry })).keys;
  if (!typingKey()) draw();
}

function row(k) {
  const msg = said[k.id];
  return `<div class="keyrow" data-key="${esc(k.id)}">
    <div class="srchead"><span><b>${esc(k.name)}</b><small>${esc(where(k))}</small></span><span class="vv ${k.state === "bad_key" ? "neg" : ""}">${esc(stateOf(k))}</span></div>
    <div class="keyline"><input type="password" autocomplete="off" autocapitalize="off" spellcheck="false" inputmode="text" maxlength="200"
      aria-label="${esc(t("k_field", { name: k.name }))}" placeholder="${esc(k.has_key ? k.masked : t("cov_key_none"))}" data-keyinput value="${esc(drafts[k.id] || "")}">
      <button type="button" class="chip" data-keyact="show" aria-pressed="false" aria-label="${esc(t("k_show"))}">👁</button></div>
    ${twin(k)}
    <div class="keybtns">${canPaste() ? `<button type="button" class="chip" data-keyact="paste">📋 ${esc(t("k_paste"))}</button>` : ""}<button type="button" class="chip" data-keyact="test">${esc(t("k_test"))}</button><button type="button" class="chip on" data-keyact="save">${esc(t("k_save"))}</button>${k.has_key ? `<button type="button" class="chip" data-keyact="remove">${esc(t("k_remove"))}</button>` : ""}</div>
    ${canPaste() ? "" : `<div class="keyhint">${esc(t("k_paste_keys"))}</div>`}
    <div class="keymsg ${msg ? msg.cls : ""}" role="status" aria-live="polite">${msg ? esc(msg.text) : ""}</div>
    <a href="${esc(k.page)}" target="_blank" rel="noopener">${esc(t("k_get"))} ↗</a></div>`;
}

function draw() {
  const box = $("#keys-edit");
  if (!box) return;
  box.innerHTML = `<h3>${esc(t("k_title"))}</h3><div class="footnote">${esc(t("k_note"))}</div>${list.map(row).join("")}`;
}

const say = (id, cls, text) => { said[id] = { cls, text }; const m = $(`#keys-edit [data-key="${id}"] .keymsg`); if (m) { m.className = `keymsg ${cls}`; m.textContent = text; } };
const fail = (e, id) => {
  if (e?.code === "masked" && id) return say(id, "bad", t("k_masked"));
  toast(t("save_error", { msg: errorText(e?.message || e?.code || "") }));
};

async function test(id, key) {
  say(id, "", t("k_testing"));
  try {
    const r = await auth.callWS({ type: "car_costs/key_test", config_entry_id: entry, source: id, ...(key ? { key } : {}) });
    if (r.ok) say(id, "ok", t("k_valid"));
    else if (r.error === "unreachable") say(id, "bad", t("k_unreachable"));
    else say(id, "bad", r.status && r.status !== 200 ? t("k_refused", { status: r.status }) : t("k_refused_plain"));
  } catch (e) { say(id, "bad", ""); fail(e, id); }
}

async function save(id, key, confirm = false) {
  try {
    const r = await auth.callWS({ type: "car_costs/key_save", config_entry_id: entry, source: id, key, ...(confirm ? { confirm } : {}) });
    list = r.keys;
    delete drafts[id];
    said[id] = key ? { cls: "ok", text: t("k_saved") } : { cls: "", text: t("k_removed") };
    if (key && list.find((x) => x.id === id)?.same_as) said[id] = { cls: "bad", text: t("k_saved_same") };
    buzz(6);
    draw();
    after();
    if (list.some((x) => x.same_as && !x.tested)) await testTwins();
  } catch (e) {
    if (e?.code !== "same_key") return fail(e, id);
    if (await confirmDialog({ title: t("k_twice_q"), text: t("k_twice_t"), ok: t("k_save") })) await save(id, key, true);
  }
}

function wire(box) {
  box.oninput = (e) => { const r = e.target.closest("[data-key]"); if (r && e.target.matches("[data-keyinput]")) drafts[r.dataset.key] = e.target.value; };
  box.onclick = async (e) => {
    const b = e.target.closest("[data-keyact]");
    if (!b) return;
    const r = b.closest("[data-key]"), id = r.dataset.key, input = r.querySelector("[data-keyinput]");
    const typed = input.value.trim();
    const k = list.find((x) => x.id === id);
    switch (b.dataset.keyact) {
      case "show": {
        const shown = input.type === "password";
        input.type = shown ? "text" : "password";
        b.setAttribute("aria-pressed", String(shown));
        return;
      }
      case "paste":
        try {
          const text = (await navigator.clipboard.readText()).trim();
          if (!text) throw new Error("empty");
          if (masked(text, k)) { say(id, "bad", t("k_masked")); return; }
          input.value = text; drafts[id] = text; say(id, "", "");
        } catch { toast(t("k_paste_no")); input.focus(); }
        return;
      case "test":
        if (masked(typed, k)) { say(id, "bad", t("k_masked")); return input.focus(); }
        if (!typed && !k?.has_key) { toast(t("k_empty")); return input.focus(); }
        return test(id, typed);
      case "save":
        if (masked(typed, k)) { say(id, "bad", t("k_masked")); return input.focus(); }   // never saved
        if (!typed) { toast(t("k_empty")); return input.focus(); }
        return save(id, typed);
      case "remove":
        if (await confirmDialog({ title: t("k_remove_q", { name: k?.name || id }), text: t("k_remove_qt"), ok: t("k_remove") })) return save(id, null);
    }
  };
}

/** True while a key is being typed: the page is not drawn again under the finger. */
export const typingKey = () => !!document.activeElement?.matches?.("#keys-edit [data-keyinput]");

/** Reads the keys (masked) and fills the box; `then` runs after a key was saved or removed. */
export async function mountKeys(configEntry, then = () => {}) {
  const box = $("#keys-edit");
  if (!box) return;
  if (configEntry !== entry) { for (const k of Object.keys(said)) delete said[k]; for (const k of Object.keys(drafts)) delete drafts[k]; }
  entry = configEntry;
  after = then;
  wire(box);
  if (list.length) draw();
  try {
    list = (await auth.callWS({ type: "car_costs/keys", config_entry_id: entry })).keys;
    if (!typingKey()) draw();
    if (list.some((x) => x.same_as && !x.tested)) await testTwins();
  } catch { box.hidden = true; }
}
