/* Where links open (0.5 rc 4): "⚡ Start and pay" in the browser chosen on this phone (where the
 * saved cards, Google Pay and the logins are), the way to a place in the maps app chosen. Kept on
 * the phone, like the language: each phone has its own browsers.
 *
 * The link stays the one saved from the QR (https only, checked by Home Assistant): only the way
 * it is handed to the browser changes. On an iPhone each browser has its own address
 * (googlechromes://, firefox://open-url?url=, microsoft-edge-https://, x-safari-https://); on
 * Android an intent names the browser's app. A browser that is not installed: the page does not
 * change within ~1.5 s. It is said once, with a button for the normal link (a tap: a window opened
 * later by itself would be blocked), and this phone then opens the normal link at once, until
 * that browser is chosen again in the settings. */

const BROWSER_KEY = "car_costs_pay_browser";
const MAPS_KEY = "car_costs_maps_app";
const MISSING_KEY = "car_costs_browser_missing";
export const BROWSERS = ["default", "chrome", "safari", "firefox", "edge"];
export const MAPS = ["default", "apple", "google", "waze"];
export const NAMES = { chrome: "Chrome", safari: "Safari", firefox: "Firefox", edge: "Edge", apple: "Apple Maps", google: "Google Maps", waze: "Waze" };
export const WAIT = 1500;   // ms: a browser that opens hides this page by then
const PACKAGES = { chrome: "com.android.chrome", firefox: "org.mozilla.firefox", edge: "com.microsoft.emmx" };

const read = (key, allowed) => { try { const v = localStorage.getItem(key); return allowed.includes(v) ? v : "default"; } catch { return "default"; } };
const write = (key, value) => { try { if (value === "default") localStorage.removeItem(key); else localStorage.setItem(key, value); } catch { /* private mode: not kept */ } };
export const payBrowser = () => read(BROWSER_KEY, BROWSERS);
/** The browsers that did not open on this phone. */
export const missingBrowsers = () => { try { return JSON.parse(localStorage.getItem(MISSING_KEY) || "[]"); } catch { return []; } };
const keepMissing = (list) => { try { if (list.length) localStorage.setItem(MISSING_KEY, JSON.stringify(list)); else localStorage.removeItem(MISSING_KEY); } catch { /* not kept */ } };
/** Chosen again: tried again. */
export const setPayBrowser = (v) => {
  const chosen = BROWSERS.includes(v) ? v : "default";
  write(BROWSER_KEY, chosen);
  keepMissing(missingBrowsers().filter((b) => b !== chosen));
};
export const mapsApp = () => read(MAPS_KEY, MAPS);
export const setMapsApp = (v) => write(MAPS_KEY, MAPS.includes(v) ? v : "default");

/** "ios", "android" or "other" (an iPad says it is a Mac, but has a touch screen). */
export function platform(ua = navigator.userAgent, touch = navigator.maxTouchPoints || 0) {
  if (/iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && touch > 1)) return "ios";
  if (/Android/.test(ua)) return "android";
  return "other";
}

/** The address that opens an https link in the browser chosen; the link itself for the
 * default browser, or where the browser has no address of its own. */
export function browserUrl(url, browser, where = platform()) {
  if (!/^https:\/\//i.test(url || "") || !browser || browser === "default") return url;
  const rest = url.replace(/^https:\/\//i, "");
  if (where === "ios") {
    if (browser === "chrome") return `googlechromes://${rest}`;
    if (browser === "firefox") return `firefox://open-url?url=${encodeURIComponent(url)}`;
    if (browser === "edge") return `microsoft-edge-https://${rest}`;
    if (browser === "safari") return `x-safari-https://${rest}`;
  }
  if (where === "android" && PACKAGES[browser] && !rest.includes("#")) {
    return `intent://${rest}#Intent;scheme=https;package=${PACKAGES[browser]};S.browser_fallback_url=${encodeURIComponent(url)};end`;
  }
  return url;
}

/** The maps app chosen, for a spot: the way there (nav), or the spot itself. Only the
 * coordinates go along. Default: Apple's maps on Apple's devices, else Google's. */
export function mapsUrl(lat, lon, { nav = true, app = mapsApp(), where = platform() } = {}) {
  const spot = `${Number(lat)},${Number(lon)}`;
  const use = app === "default" ? (where === "ios" || (where === "other" && /Macintosh/.test(navigator.userAgent)) ? "apple" : "google") : app;
  if (use === "apple") return nav ? `https://maps.apple.com/?daddr=${spot}&dirflg=d` : `https://maps.apple.com/?ll=${spot}&q=${spot}`;
  if (use === "waze") return `https://waze.com/ul?ll=${encodeURIComponent(spot)}&navigate=${nav ? "yes" : "no"}`;
  return nav ? `https://www.google.com/maps/dir/?api=1&destination=${spot}&travelmode=driving` : `https://www.google.com/maps/search/?api=1&query=${spot}`;
}

/** Opens `url` in the browser chosen. false: nothing special to do (the link opens by itself,
 * also once that browser did not open on this phone). `missing(name, url)` is told when it did
 * not open: once, then the normal link is used. */
export function openInBrowser(url, { browser = payBrowser(), where = platform(), missing = () => {} } = {}) {
  const special = browserUrl(url, browser, where);
  if (special === url || missingBrowsers().includes(browser)) return false;
  let left = false;
  const gone = () => { if (document.hidden) left = true; };
  const blur = () => { left = true; };
  document.addEventListener("visibilitychange", gone);
  window.addEventListener("pagehide", blur);
  window.addEventListener("blur", blur);
  try { location.href = special; } catch { /* the scheme is refused: as not installed */ }
  setTimeout(() => {
    document.removeEventListener("visibilitychange", gone);
    window.removeEventListener("pagehide", blur);
    window.removeEventListener("blur", blur);
    if (left || document.hidden) return;
    // not installed: said once, with the normal link; from now on the normal link at once
    keepMissing([...new Set([...missingBrowsers(), browser])]);
    missing(NAMES[browser] || browser, url);
  }, WAIT);
  return true;
}
