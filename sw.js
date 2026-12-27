// Network first, same origin only. market.json, market.signed and version.json are never answered from the store, or the page would report a check that did not happen. cache: "no-cache" gets past the 10 minutes GitHub Pages lets browsers keep a file. Upbit is never cached
const STORE = "xrp-brief";
self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(caches.open(STORE).then(store => store.addAll(["./", "manifest.webmanifest", "icon-192.png", "past.json"].map(name => new Request(name, { cache: "no-cache" })))));
});
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  const address = new URL(e.request.url);
  if (e.request.method !== "GET" || address.origin !== location.origin || /(market|version)\.json$|\.signed$/.test(address.pathname)) return;
  e.respondWith((async () => {
    const store = await caches.open(STORE);
    try {
      const res = await fetch(e.request.url, { cache: "no-cache" });
      if (res.ok) await store.put(e.request.url.split(/[?#]/)[0], res.clone());
      return res;
    } catch (error) {
      const old = await store.match(e.request.url.split(/[?#]/)[0]);
      if (old) return old;
      throw error;
    }
  })());
});
