/* Car Costs web app service worker. The network comes first for every file of the app (and never the
 * browser's own HTTP cache), so a new version is used at once; the cache is only the offline reserve,
 * also while Home Assistant restarts. Home Assistant fills in the version when it sends this file. */
const CACHE = "car-costs-__VERSION__";
const SHELL = [
  "index.html", "manifest.webmanifest",
  ...["app.css", "app.js", "auth.js", "i18n.js", "ui.js", "update.js", "forms.js", "charts.js", "phones.js", "car.js", "map.js", "search.js", "drawer.js", "cards.js", "homeplaces.js", "locate.js", "qr.js", "alerts.js", "keys.js", "points.js", "open.js", "icons.js",
    "qrread.js", "vendor/qrcode.js", "vendor/jsQR.js", "vendor/leaflet.js", "vendor/leaflet.css", "news.json", "icon-192.png", "icon-512.png", "apple-touch-icon.png"].map((u) => `${u}?v=__VERSION__`),
];
// versions whose open pages did not update by themselves: they are reloaded from here
const OLD_PAGES = /^car-costs-(0\.[0-3]\.|0\.4\.0b1$)/;

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: "reload" }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("message", (e) => { if (e.data === "SKIP_WAITING") self.skipWaiting(); });

self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    const old = (await caches.keys()).filter((k) => k !== CACHE);
    await Promise.all(old.map((k) => caches.delete(k)));
    await self.clients.claim();
    if (old.some((k) => OLD_PAGES.test(k))) for (const c of await self.clients.matchAll({ type: "window" })) c.navigate(c.url).catch(() => {});
  })());
});

// A receipt shared from the mail app (Android: Share → Car Costs, see the manifest's share_target):
// kept here only until the page has read it, then the page deletes it.
async function shared(request) {
  try {
    const file = (await request.formData()).get("receipt");
    if (file && typeof file !== "string") {
      const cache = await caches.open("car-costs-share");
      await cache.put("shared-receipt", new Response(file, { headers: { "Content-Type": file.type || "application/octet-stream", "X-Name": encodeURIComponent(file.name || "receipt") } }));
    }
  } catch { /* nothing usable was shared: the page says so */ }
  return Response.redirect("index.html?share=1", 303);
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method === "POST" && url.pathname === "/car_costs_static/app/share-receipt") return e.respondWith(shared(e.request));
  // Only the app's own files; /api and /auth always go to Home Assistant.
  if (e.request.method !== "GET" || !url.pathname.startsWith("/car_costs_static/app/")) return;
  const kept = () => caches.match(e.request, { ignoreSearch: true });
  e.respondWith(
    fetch(e.request, { cache: "no-store" })
      .then(async (res) => {
        if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); return res; }
        return (await kept()) || res;                // Home Assistant is still starting
      })
      .catch(() => kept().then((r) => r || caches.match("index.html", { ignoreSearch: true }))),
  );
});
