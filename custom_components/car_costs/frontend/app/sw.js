/* Car Costs web app service worker. The network comes first for every file of the app (and never the
 * browser's own HTTP cache), so a new version is used at once; the cache is only the offline reserve. */
const CACHE = "car-costs-0.4.0b1";
const SHELL = [
  "index.html", "app.css", "app.js", "auth.js", "i18n.js", "ui.js", "forms.js", "charts.js", "phones.js", "car.js", "map.js", "vendor/qrcode.js", "vendor/leaflet.js", "vendor/leaflet.css",
  "manifest.webmanifest", "icon-192.png", "icon-512.png", "apple-touch-icon.png",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: "reload" }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    const old = (await caches.keys()).filter((k) => k !== CACHE);
    await Promise.all(old.map((k) => caches.delete(k)));
    await self.clients.claim();
    // An older version was running: the open pages reload once into this one.
    if (old.length) for (const c of await self.clients.matchAll({ type: "window" })) c.navigate(c.url).catch(() => {});
  })());
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  // Only the app's own files; /api and /auth always go to Home Assistant.
  if (e.request.method !== "GET" || !url.pathname.startsWith("/car_costs_static/app/")) return;
  e.respondWith(
    fetch(e.request, { cache: "no-store" })
      .then((res) => {
        if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); }
        return res;
      })
      .catch(() => caches.match(e.request, { ignoreSearch: true }).then((r) => r || caches.match("index.html", { ignoreSearch: true }))),
  );
});
