// Offline copy of the adhkar site. build.py fills in the version and the file list and writes docs/sw.js.
// Pages: the network first (4 seconds), then the saved copy. Assets carry a content hash, so the saved copy is right.
// Only caches that start with "adhkar-" are touched: other sites share this origin.
'use strict';
var CACHE = 'adhkar-d6e3c3124a58';
var FONTS = 'adhkar-fonts';
var FILES = ["./", "./azkar-alsabah/", "./azkar-almasaa/", "./azkar-alnawm/", "./azkar-baad-alsalah/", "./azkar-alistiqaz/", "./dua-alistikhara/", "./dua-alsafar/", "./dua-almasjid/", "./dua-alhamm-walkarb/", "./dua-almanzil/", "./azkar-aladhan/", "./dua-libs-althawb/", "./azkar-alwudu/", "./dua-almareed/", "./dua-almatar/", "./dua-altaam/", "./dua-alkhalaa/", "./dua-salat-aljanaza/", "./dua-alqunut/", "./dua-alghadab/", "./dua-alutas/", "./dua-alsouq/", "./dua-man-raa-mubtala/", "./kaffarat-almajlis/", "./dua-aliftar/", "./dua-alistiftah/", "./dua-qada-aldayn/", "./dua-ruyat-alhilal/", "./altashahhud/", "./dua-alrukoo-walsujood/", "./sebha/", "./style.css?v=35973374", "./app.js?v=d5ad2bb6", "./icon.png"];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return c.addAll(FILES.map(function (f) { return new Request(f, { cache: 'no-cache' }); }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf('adhkar-') === 0 && k !== CACHE && k !== FONTS; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

var isFont = function (url) { return url.hostname === 'fonts.gstatic.com' || url.hostname === 'fonts.googleapis.com'; };

// The page sends the font files it has just used, so they are there offline after the first visit too.
self.addEventListener('message', function (e) {
  var list = (e.data && e.data.fonts) || [];
  e.waitUntil(caches.open(FONTS).then(function (c) {
    return Promise.all(list.filter(function (u) { return isFont(new URL(u)); }).map(function (u) {
      return c.match(u).then(function (hit) { return hit || c.add(new Request(u, { mode: 'cors', credentials: 'omit' })).catch(function () {}); });
    }));
  }));
});

self.addEventListener('fetch', function (e) {
  var req = e.request, url = new URL(req.url);
  if (req.method !== 'GET') return;
  if (isFont(url)) {
    e.respondWith(caches.open(FONTS).then(function (c) {
      return c.match(req.url).then(function (hit) {
        return hit || fetch(req).then(function (res) { if (res.ok) c.put(req.url, res.clone()); return res; });
      });
    }));
    return;
  }
  if (url.origin !== location.origin || url.href.indexOf(self.registration.scope) !== 0) return;
  if (req.mode === 'navigate') {
    var path = url.pathname.replace(/index\.html$/, '');
    var saved = function () {
      return caches.open(CACHE).then(function (c) { return c.match(url.origin + path.replace(/([^\/])$/, '$1/')); })
        // Same as GitHub Pages: an address without its last slash goes to the one with it, or ../style.css would break.
        .then(function (hit) { return hit && !/\/$/.test(path) ? Response.redirect(url.origin + path + '/', 302) : hit; });
    };
    e.respondWith(new Promise(function (resolve, reject) {
      var timer = setTimeout(function () { saved().then(function (hit) { if (hit) resolve(hit); }); }, 4000);
      fetch(req).then(function (res) { clearTimeout(timer); resolve(res); }, function (err) {
        clearTimeout(timer);
        saved().then(function (hit) { if (hit) resolve(hit); else reject(err); });
      });
    }));
    return;
  }
  e.respondWith(caches.open(CACHE).then(function (c) { return c.match(req); }).then(function (hit) { return hit || fetch(req); }));
});
