// Counters for the adhkar pages. Progress stays in this browser for the day; nothing is sent anywhere.
(function () {
  'use strict';
  var day = new Date().toISOString().slice(0, 10);
  var store = {
    get: function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
  };
  var times = function (n) { return n === 1 ? 'مرة واحدة' : n === 2 ? 'مرتان' : n <= 10 ? n + ' مرات' : n + ' مرة'; };
  var buzz = function (ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* no vibration */ } };

  var list = document.querySelector('.list');
  if (list) {
    var key = 'adhkar:' + location.pathname + ':' + day;
    var state = store.get(key) || {};
    var items = Array.prototype.slice.call(document.querySelectorAll('.dhikr'));
    var doneEl = document.querySelector('.bar .done');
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
    };
    items.forEach(function (li) {
      li.querySelector('.tap').addEventListener('click', function () {
        var id = li.getAttribute('data-id'), need = +li.getAttribute('data-n');
        var got = state[id] || 0;
        if (got >= need) return;
        state[id] = got + 1;
        store.set(key, state);
        buzz(state[id] >= need ? 60 : 12);
        paint();
        if (state[id] >= need) {
          var next = items.filter(function (x) { return !x.classList.contains('done'); })[0];
          if (next) next.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      });
    });
    document.querySelector('.reset').addEventListener('click', function () { state = {}; store.set(key, state); paint(); });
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
})();
