/* RoadWatch AI — Service Worker
   Cache-first for static assets, network-first for API.
   Background sync for queued reports when offline.
*/
const CACHE_VER    = 'rw-v2';
const STATIC_CACHE = CACHE_VER + '-static';
const API_CACHE    = CACHE_VER + '-api';

const STATIC_PRECACHE = [
  '/',
  '/detect',
  '/map',
  '/dashboard',
  '/report',
  '/leaderboard',
  '/static/css/main.css',
  '/static/js/main.js',
  '/static/js/map.js',
  '/static/js/i18n.js',
  '/manifest.json',
];

/* ── Install: pre-cache static shell ─────────────────────────────────────── */
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then(cache => cache.addAll(STATIC_PRECACHE).catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

/* ── Activate: delete stale caches ──────────────────────────────────────── */
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(k => k.startsWith('rw-') && k !== STATIC_CACHE && k !== API_CACHE)
          .map(k => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

/* ── Fetch: routing strategy ─────────────────────────────────────────────── */
self.addEventListener('fetch', event => {
  const { request } = event;
  const url = new URL(request.url);

  /* Skip non-GET and cross-origin */
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;

  /* API routes: network-first, fall back to cache */
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirst(request, API_CACHE));
    return;
  }

  /* Uploads: network only (dynamic user content) */
  if (url.pathname.startsWith('/uploads/')) return;

  /* Everything else: cache-first (static assets + page shells) */
  event.respondWith(cacheFirst(request, STATIC_CACHE));
});

async function cacheFirst(request, cacheName) {
  const cached = await caches.match(request, { ignoreSearch: false });
  if (cached) return cached;
  try {
    const response = await fetch(request);
    if (response.ok) {
      const cache = await caches.open(cacheName);
      cache.put(request, response.clone());
    }
    return response;
  } catch {
    return new Response('Offline — cached version not available', { status: 503 });
  }
}

async function networkFirst(request, cacheName) {
  try {
    const response = await fetch(request);
    if (response.ok) {
      const cache = await caches.open(cacheName);
      cache.put(request, response.clone());
    }
    return response;
  } catch {
    const cached = await caches.match(request);
    if (cached) return cached;
    return new Response(JSON.stringify({ error: 'offline', cached: false }), {
      status: 503,
      headers: { 'Content-Type': 'application/json' },
    });
  }
}

/* ── Background Sync: drain queued reports ───────────────────────────────── */
self.addEventListener('sync', event => {
  if (event.tag === 'rw-report-sync') {
    event.waitUntil(drainReportQueue());
  }
});

async function drainReportQueue() {
  const db      = await openQueueDB();
  const queued  = await getAllQueued(db);
  for (const item of queued) {
    try {
      const resp = await fetch(item.url, {
        method:  item.method,
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify(item.data),
      });
      if (resp.ok) await deleteQueued(db, item.id);
    } catch {
      /* keep in queue for next sync */
    }
  }
}

/* ── IndexedDB helpers for the offline report queue ─────────────────────── */
function openQueueDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open('rw-queue', 1);
    req.onupgradeneeded = e => e.target.result.createObjectStore('queue', { keyPath: 'id', autoIncrement: true });
    req.onsuccess = e => resolve(e.target.result);
    req.onerror   = e => reject(e.target.error);
  });
}

function getAllQueued(db) {
  return new Promise((resolve, reject) => {
    const tx  = db.transaction('queue', 'readonly');
    const req = tx.objectStore('queue').getAll();
    req.onsuccess = e => resolve(e.target.result || []);
    req.onerror   = e => reject(e.target.error);
  });
}

function deleteQueued(db, id) {
  return new Promise((resolve, reject) => {
    const tx  = db.transaction('queue', 'readwrite');
    const req = tx.objectStore('queue').delete(id);
    req.onsuccess = () => resolve();
    req.onerror   = e => reject(e.target.error);
  });
}
