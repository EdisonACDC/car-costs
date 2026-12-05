/* Car Costs panel for Home Assistant's side menu.
 *
 * Home Assistant gives this element `hass`. The glass app runs in a same-origin iframe and uses
 * `hass.fetchWithAuth` through this window, so there is no second login. The iframe follows
 * Home Assistant's light/dark theme and the language of the user's profile. */

const APP = "/car_costs_static/app/index.html";
const VERSION = "__VERSION__";
const NAMES = { it: "Costi Auto", de: "Autokosten", en: "Car Costs", cs: "Náklady na auto" };

class CarCostsPanel extends HTMLElement {
  constructor() {
    super();
    this._narrow = false;
    this._hass = null;
    this.attachShadow({ mode: "open" }).innerHTML = `
      <style>
        :host{display:block;height:100vh;height:100dvh;background:var(--primary-background-color,#0c3b2e)}
        .wrap{display:flex;flex-direction:column;height:100%;min-height:0}
        .bar{display:none;align-items:center;gap:4px;height:var(--header-height,56px);padding:0 4px;flex:none;
          background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff);box-sizing:border-box;
          font-family:var(--ha-font-family-body,Roboto,"Noto",sans-serif)}
        :host([narrow]) .bar{display:flex}
        .bar button{width:48px;height:48px;border:0;background:none;color:inherit;font-family:inherit;font-size:24px;cursor:pointer;border-radius:50%}
        .bar b{font-size:20px;font-weight:500}
        iframe{flex:1;min-height:0;width:100%;height:100%;border:0;display:block;background:transparent;color-scheme:normal}
      </style>
      <div class="wrap">
        <div class="bar"><button aria-label="Menu" id="menu">☰</button><b></b></div>
        <iframe title="Car Costs" allow="camera; clipboard-write; geolocation"></iframe>
      </div>`;
    this.shadowRoot.getElementById("menu").addEventListener("click", () =>
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })));
    this._frame = this.shadowRoot.querySelector("iframe");
    this._frame.addEventListener("load", () => { this._applyTheme(); this._tellLanguage(); });
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    window.__carCostsHass = hass;           // read by the app inside the iframe (same origin)
    const language = this._language();
    const spoke = this._lang !== language;
    if (spoke) { this._lang = language; this._name(); }
    if (first) {
      this._followNotice();
      const open = !this._receipt ? "" : this._receipt === "add" ? "&add=charge" : this._receipt === "scan" ? "&scan=1" : `&receipt=${this._receipt}`;
      this._frame.src = `${APP}?embed=1&v=${VERSION}&${this._params()}${open}`;
      this._receipt = null;
    }
    // Home Assistant sets `hass` on every state change in the house: only a changed theme is written
    // (any write, even of the same value, restyles the iframe and makes the glass panels flicker).
    else {
      if (this._theme !== (this._dark() ? "dark" : "light")) this._applyTheme();
      if (spoke) this._tellLanguage();     // the app redraws itself, no reload
    }
  }
  get hass() { return this._hass; }

  set narrow(value) { this._narrow = !!value; this.toggleAttribute("narrow", this._narrow); }
  get narrow() { return this._narrow; }
  set panel(_) {}
  set route(_) { this._followNotice(); }

  /** /costi-auto?receipt=<id>: the "charge finished" notice was tapped; ?scan=1: "scan the QR". */
  _followNotice() {
    const asked = new URLSearchParams(window.location.search);
    const id = asked.get("add") === "charge" ? "add" : asked.get("scan") === "1" ? "scan" : asked.get("receipt");
    if (!id || (id !== "add" && id !== "scan" && !/^[0-9a-f]{6,32}$/.test(id))) return;
    try { history.replaceState(history.state, "", window.location.pathname); } catch { /* not allowed */ }
    if (this._frame.contentWindow?.__carCostsOpen) this._frame.contentWindow.__carCostsOpen(id);
    else this._receipt = id;
  }

  _dark() { return !!this._hass?.themes?.darkMode; }
  _language() { return this._hass?.locale?.language || this._hass?.language || ""; }
  _params() {
    return new URLSearchParams({ theme: this._dark() ? "dark" : "light", lang: this._language() }).toString();
  }
  _name() {
    const name = NAMES[this._lang.slice(0, 2)] || NAMES.en;
    this.shadowRoot.querySelector(".bar b").textContent = name;
    this._frame.title = name;
  }
  _tellLanguage() {
    try { this._frame.contentWindow?.__carCostsLanguage?.(this._lang); } catch { /* not loaded yet */ }
  }
  _applyTheme() {
    const theme = this._dark() ? "dark" : "light";
    try {
      const root = this._frame.contentDocument?.documentElement;
      if (!root) return;
      if (root.dataset.theme !== theme) root.dataset.theme = theme;
      this._theme = theme;
    } catch { /* not loaded yet */ }
  }
}

if (!customElements.get("car-costs-panel")) customElements.define("car-costs-panel", CarCostsPanel);
