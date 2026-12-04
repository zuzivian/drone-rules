/* Offline support: app shell and data are cached on install; map tiles you have viewed are kept for later.
   Bump VERSION whenever app files or data change so phones pick up the new rules. */
<<<<<<< HEAD
const VERSION = "b761c55e42";
=======
const VERSION = "b761c55e42";
>>>>>>> origin/main
const SHELL = ["./", "index.html", "app.js", "plan.js", "route-core.js", "route.js", "app.css", "data.js", "map-data.js", "about.html", "list.html",
  "manifest.webmanifest", "icon.svg", "icon-180.png", "icon-512.png", "vendor/leaflet/leaflet.js", "vendor/leaflet/leaflet.css"];
const TILE_CACHE = "tiles-v1", MAX_TILES = 600;

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== TILE_CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function trimTiles() {
  const c = await caches.open(TILE_CACHE), keys = await c.keys();
  for (let i = 0; i < keys.length - MAX_TILES; i++) await c.delete(keys[i]);
}

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;
  if (url.hostname === "tile.openstreetmap.org") {
    // Tiles: cache first, only tiles the user actually looked at (no bulk prefetching, per OSM tile policy).
    e.respondWith(caches.open(TILE_CACHE).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok || res.type === "opaque") { await c.put(e.request, res.clone()); trimTiles(); }
      return res;
    }).catch(() => new Response("", { status:504 })));
    return;
  }
  // Never cache live TFRs or analytics: a stale "no TFRs" answer would be worse than none.
  if (url.origin !== location.origin || url.pathname.startsWith("/_vercel/") || url.pathname.startsWith("/api/")) return;
  // App files: network first so rule updates arrive fast, cache when offline.
  e.respondWith(fetch(e.request).then(res => {
    // Clone now: by the time caches.open() resolves the page may already be reading the body.
    if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return res;
  }).catch(() => caches.match(e.request, { ignoreSearch:true }).then(r => r || caches.match("index.html"))));
});
