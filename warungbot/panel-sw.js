// Panel tetap terbuka walaupun botnya mati, supaya bisa memberi tahu cara menyalakannya.
self.addEventListener('install',e=>e.waitUntil(caches.open('panel').then(c=>c.addAll(['/','/setelan'])).then(()=>skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(clients.claim()));
self.addEventListener('fetch',e=>{const p=new URL(e.request.url).pathname;if(e.request.method!=='GET'||!['/','/setelan'].includes(p))return;
 e.respondWith(fetch(e.request).then(r=>{const s=r.clone();if(r.ok)e.waitUntil(caches.open('panel').then(c=>c.put(p,s)));return r}).catch(()=>caches.match(p)))});
