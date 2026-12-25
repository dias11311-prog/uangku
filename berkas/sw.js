const CACHE = 'berkas-v1';
const ASSETS = ['./', 'index.html', 'app.css', 'app.js', 'engine.js', 'lib/pdf-lib.min.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png',
  '../inter-400.woff2', '../inter-600.woff2', '../inter-700.woff2'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS))); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('berkas-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// Kode aplikasi: internet dulu, salinan kalau offline. Library, font, ikon: salinan dulu.
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE), hit = await cache.match(req, { ignoreSearch: true });
    if (hit && /\/lib\/|\.(woff2|png)$/.test(url.pathname)) return hit;
    try {
      const res = await fetch(req, { cache: 'no-cache', signal: hit ? AbortSignal.timeout(4000) : undefined });
      if (res.ok) await cache.put(req, res.clone());
      return res;
    } catch (err) {
      if (hit) return hit;
      throw err;
    }
  })());
});
