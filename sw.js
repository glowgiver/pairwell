/* Pairwell service worker.
   Update rule: bump CACHE whenever files have changed. */

const CACHE = "hub-v120";

const SHELL = [
  "./",
  "./index.html",
  /* Stamped by the build with a content hash; the pages request these exact
     URLs, so the cache key matches. Bare "./app.css" would never be hit. */
  "./app.css?v=21a58e2e",
  "./app.js?v=06c2bb4c",
  "./manifest.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./skincare/",
  "./hair/",
  "./workout/",
  "./kitchen/",
  "./style/",
  /* Style illustrations, stamped by build_sw.py from whatever is in
     hub/style/img/. The fetch handler would cache them on first view anyway,
     but "first view" means online, and an outfit you cannot see in a shop is
     the one place this page is used. Empty until the first one is generated. */
  // <style-img>
  "./style/img/evening-out.png?v=37b940c9",
  "./style/img/hair.jpg?v=16c813dd",
  "./style/img/parent-evening.png?v=106c8679",
  "./style/img/school-day.png?v=a634dd2e",
  "./style/img/weekend.png?v=43c2ad95",
  // </style-img>
];

// Install: cache each shell file individually.
// cache.addAll() is all-or-nothing — one failing URL used to drop the entire
// shell silently, which meant no styling and no pages offline.
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => Promise.all(
        SHELL.map((url) =>
          cache.add(new Request(url, { cache: "reload" })).catch((err) => {
            console.warn("[sw] could not cache", url, err);
          })
        )
      ))
      .then(() => self.skipWaiting())
  );
});

// Activate: drop old cache versions
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

// Pages: newest version first, the cached one when offline or after 2.5 s of
// bad signal. Everything else carries a content hash, so cache first is safe.
// waitUntil keeps the worker alive until the copy is stored; without it iOS may
// stop the worker first and the phone stays on an old version.
self.addEventListener("fetch", (event) => {
  const req = event.request;

  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) {
    return;
  }

  const page = req.mode === "navigate";
  const fresh = fetch(req, page ? { cache: "no-cache" } : {}).then((res) => {
    if (res.status === 200) {
      const copy = res.clone();
      event.waitUntil(caches.open(CACHE).then((cache) => cache.put(req, copy)));
    }
    return res;
  });
  event.waitUntil(fresh.catch(() => {}));

  event.respondWith(
    caches.match(req).then((cached) => {
      if (!cached) return fresh;
      if (!page) return cached;
      return Promise.race([
        fresh.then((res) => (res.status >= 500 ? cached : res)),
        new Promise((done) => setTimeout(done, 2500, cached)),
      ]).catch(() => cached);
    })
  );
});
