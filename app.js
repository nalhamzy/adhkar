// Counters, text size and the offline copy for the adhkar pages. Progress stays in this browser for the day.
(function () {
  'use strict';
  var me = document.currentScript;
  // The visitor's own date: the UTC date would change at 3 or 4 in the morning in the Gulf.
  var now = new Date();
  var day = now.getFullYear() + '-' + ('0' + (now.getMonth() + 1)).slice(-2) + '-' + ('0' + now.getDate()).slice(-2);
  var store = {
    get: function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
  };
  var times = function (n) { return n === 1 ? 'مرة واحدة' : n === 2 ? 'مرتان' : n <= 10 ? n + ' مرات' : n + ' مرة'; };
  var buzz = function (ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* no vibration */ } };

  // Text size: five steps, the same list as the small script in the page head that applies it before first paint.
  var SIZES = [1, 1.2, 1.45, 1.75, 2.1], BIG = 3; // BIG: the step the one-tap "large text" button goes to
  var up = document.querySelector('.fs-up'), dn = document.querySelector('.fs-dn'), big = document.querySelector('.big');
  if (up) {
    var step = Math.min(SIZES.length - 1, Math.max(0, +store.get('adhkar:fs') || 0));
    var size = function (move) {
      step = Math.min(SIZES.length - 1, Math.max(0, step + move));
      document.documentElement.style.setProperty('--fs', SIZES[step]);
      up.disabled = step === SIZES.length - 1;
      dn.disabled = step === 0;
      if (big) big.setAttribute('aria-pressed', step >= BIG ? 'true' : 'false');
      if (move) store.set('adhkar:fs', step);
    };
    up.addEventListener('click', function () { size(1); });
    dn.addEventListener('click', function () { size(-1); });
    if (big) big.addEventListener('click', function () { size(step >= BIG ? -step : BIG - step); });
    size(0);
  }

  var list = document.querySelector('.list');
  if (list) {
    var key = 'adhkar:' + location.pathname + ':' + day;
    var state = store.get(key) || {};
    var items = Array.prototype.slice.call(document.querySelectorAll('.dhikr'));
    var doneEl = document.querySelector('.bar .done');
    var fab = document.querySelector('.fab');
    var away = false; // true once the reader has scrolled past the list
    var last = null; // the dhikr tapped last; the sebha button stays on it until it is complete
    var paint = function () {
      var done = 0;
      items.forEach(function (li) {
        var need = +li.getAttribute('data-n'), got = state[li.getAttribute('data-id')] || 0;
        var left = Math.max(0, need - got);
        li.querySelector('.left').textContent = left === 0 ? 'تم' : 'باقٍ ' + times(left);
        li.classList.toggle('done', left === 0);
        if (left === 0) done++;
      });
      doneEl.textContent = done;
      if (fab) {
        var cur = current();
        items.forEach(function (li) { li.classList.toggle('now', li === cur); });
        fab.hidden = !cur || away;
        if (cur) fab.querySelector('b').textContent = +cur.getAttribute('data-n') - (state[cur.getAttribute('data-id')] || 0);
      }
    };
    var current = function () {
      if (last && !last.classList.contains('done')) return last;
      return items.filter(function (x) { return !x.classList.contains('done'); })[0] || null;
    };
    // A dhikr taller than the screen is shown from its first line, a short one in the middle.
    var show = function (li) {
      li.scrollIntoView({ behavior: 'smooth', block: li.offsetHeight > window.innerHeight * 0.6 ? 'start' : 'center' });
    };
    items.forEach(function (li) {
      li.querySelector('.tap').addEventListener('click', function () {
        last = li;
        var id = li.getAttribute('data-id'), need = +li.getAttribute('data-n');
        var got = state[id] || 0;
        if (got >= need) return;
        state[id] = got + 1;
        store.set(key, state);
        buzz(state[id] >= need ? 60 : 12);
        paint();
        if (state[id] >= need) {
          var next = items.filter(function (x) { return !x.classList.contains('done'); })[0];
          if (next) show(next);
        }
      });
    });
    document.querySelector('.reset').addEventListener('click', function () { state = {}; last = null; store.set(key, state); paint(); });
    if (fab && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (seen) { away = !seen[seen.length - 1].isIntersecting; paint(); }).observe(list);
    }
    if (fab) {
      fab.addEventListener('click', function () {
        var cur = current();
        if (!cur) return;
        var box = cur.getBoundingClientRect();
        if (box.bottom < 60 || box.top > window.innerHeight - 60) show(cur);
        cur.querySelector('.tap').click();
      });
    }
    paint();
  }

  var bead = document.getElementById('s-tap');
  if (bead) {
    var s = store.get('sebha') || { text: 'سُبْحَانَ اللَّهِ', count: 0, total: 0, goal: 100 };
    var text = document.getElementById('s-text'), count = document.getElementById('s-count');
    var goal = document.getElementById('s-goal'), total = document.getElementById('s-total');
    var picks = Array.prototype.slice.call(document.querySelectorAll('.pick'));
    var show = function () {
      text.textContent = s.text;
      count.textContent = s.count;
      goal.value = String(s.goal);
      total.textContent = 'المجموع على هذا الجهاز: ' + s.total;
      picks.forEach(function (p) { p.setAttribute('aria-pressed', p.getAttribute('data-t') === s.text ? 'true' : 'false'); });
      store.set('sebha', s);
    };
    bead.addEventListener('click', function () {
      s.count++; s.total++;
      buzz(s.count % +s.goal === 0 ? 120 : 10);
      show();
    });
    picks.forEach(function (p) { p.addEventListener('click', function () { s.text = p.getAttribute('data-t'); s.count = 0; show(); }); });
    goal.addEventListener('change', function () { s.goal = +goal.value; show(); });
    document.getElementById('s-reset').addEventListener('click', function () { s.count = 0; show(); });
    show();
  }

  // Offline copy. The "saved" line appears only once the service worker has stored every page.
  if (me && 'serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register(new URL('sw.js', me.src).pathname).then(function () {
        return navigator.serviceWorker.ready;
      }).then(function (reg) {
        var off = document.querySelector('.off');
        if (off) off.hidden = false;
        var fonts = performance.getEntriesByType('resource').map(function (r) { return r.name; })
          .filter(function (u) { return /^https:\/\/fonts\.(gstatic|googleapis)\.com\//.test(u); });
        if (reg.active && fonts.length) reg.active.postMessage({ fonts: fonts });
      }).catch(function () { /* the pages still work online */ });
    });
  }
})();
