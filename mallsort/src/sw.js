// Stockroom's offline copy (the website): everything the game needs, kept by the browser on the first visit, so once
// visited or installed it plays with no connection. The page and the game's script are fetched fresh while there's a
// connection (a new build shows at once) and come from the copy when there isn't one, or when it's too slow to wait
// for; the papers and icons come from the copy. Each build keeps its own copy and drops the old ones.
// The music's songs (about 1 MB each), the storm's two files (5 MB) and the radio's and the PA's clips (6–25 kB each) keep a copy of
// their own, MUSIC, across builds: the first time a track is played online the whole file is kept, and from then on
// it's answered from that copy. A song or a storm file is kept in the background while the player's range requests
// go to the network; every answer to those is one the worker builds: Chrome's player stops if its answers change kind
// partway (network, then copy). A clip (the radio's or the PA's), fetched whole, is kept from the answer itself. A kept track the game no longer
// plays (not in TRACKS) is dropped. Options → Keep all music offline (the installed app) keeps them all at once.
const CACHE = 'mallsort-/*BUILD*/', FILES = /*FILES*/, MUSIC = 'mallsort-music', MUSIC_PATH = /\/music\/(\w+(?:\/\w+)?)\.webm$/, TRACKS = /*TRACKS*/;
const WAIT = 3000; // ms: how long a page or the script waits for the network before the copy stands in
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('mallsort-') && k !== CACHE && k !== MUSIC).map(k => caches.delete(k))))
    .then(() => caches.open(MUSIC)).then(c => c.keys().then(rs => Promise.all(rs.filter(r => { const m = MUSIC_PATH.exec(new URL(r.url).pathname); return !m || !TRACKS.includes(m[1]); }).map(r => c.delete(r)))))
    .then(() => self.clients.claim()));
});
const fromCopy = req => caches.match(req, { ignoreSearch: true });
const fresh = req => /\.(html|js|webmanifest)$/.test(new URL(req.url).pathname) || req.mode === 'navigate';
const keeping = {}; // a track's whole file being kept, by URL
async function music(e) {
  // the game keeping every track at once (Options → Keep all music offline) puts them in the copy itself
  if (e.request.headers.get('x-keep')) return fetch(e.request);
  const req = e.request, url = req.url.split('?')[0], c = await caches.open(MUSIC), hit = await c.match(url);
  if (!hit && !req.headers.get('range')) {
    // a whole file asked for (the radio's clips): fetched once, kept, and answered
    const r = await fetch(req); if (r.ok && r.status === 200) e.waitUntil(c.put(url, r.clone()).catch(() => {}));
    return r;
  }
  if (!hit) {
    if (!keeping[url]) { keeping[url] = fetch(url).then(r => r.ok && r.status === 200 ? c.put(url, r) : null).catch(() => {}).then(() => { delete keeping[url]; }); e.waitUntil(keeping[url]); }
    // made over as the copy's answers are: a player that gets its first answers from the network and later ones from
    // the copy stops with a data source error when they differ in kind, so every answer here is one we build
    const r = await fetch(req), h = new Headers();
    ['content-type', 'content-range', 'content-length', 'accept-ranges'].forEach(k => { const v = r.headers.get(k); if (v) h.set(k, v); });
    return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
  }
  const range = /bytes=(\d+)-(\d*)/.exec(req.headers.get('range') || '');
  if (!range) return hit;
  const b = await hit.blob(), s = +range[1], end = range[2] ? Math.min(+range[2], b.size - 1) : b.size - 1;
  return new Response(b.slice(s, end + 1), { status: 206, headers: { 'Content-Type': hit.headers.get('content-type') || 'audio/webm', 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${s}-${end}/${b.size}`, 'Content-Length': String(end - s + 1) } });
}
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  if (MUSIC_PATH.test(new URL(req.url).pathname)) { e.respondWith(music(e)); return; }
  if (!fresh(req)) { e.respondWith(fromCopy(req).then(r => r || fetch(req))); return; }
  e.respondWith(new Promise(done => {
    let settled = false; const finish = r => { if (!settled && r) { settled = true; done(r); } };
    const net = fetch(req).then(r => {
      if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      finish(r); return r;
    }).catch(() => fromCopy(req).then(r => finish(r || Response.error())));
    setTimeout(() => fromCopy(req).then(r => finish(r)), WAIT);
    net.then(r => { if (!settled) finish(r); });
  }));
});
