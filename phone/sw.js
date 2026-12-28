// Lets the app open without internet. The page itself is always fetched fresh when there is a connection.
const NAME = 'phone-c9aedcbe', FILES = ["./","app.js?v=c9aedcbe","app.css?v=c9aedcbe","speech.js","manifest.webmanifest","anton.woff2","guy.woff2","icon-180.png","logo.webp","sora.woff2"];
self.oninstall = e => { self.skipWaiting(); e.waitUntil(caches.open(NAME).then(c => c.addAll(FILES.map(f => new Request(f, {cache: 'reload'}))))); };
self.onactivate = e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('phone-') && n !== NAME).map(n => caches.delete(n)))).then(() => self.clients.claim()));
self.onfetch = e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin || !u.pathname.startsWith('/phone')) return;
  if (e.request.mode === 'navigate') e.respondWith(fetch(e.request).catch(() => caches.match('./', {ignoreSearch: true})));
  else e.respondWith(caches.open(NAME).then(async c => await c.match(e.request) || await fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; })));
};
