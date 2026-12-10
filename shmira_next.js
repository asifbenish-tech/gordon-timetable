// כרטיס "השמירה הקרובה שלי" לפורטל הצוות (gordon-staff).
// שימוש בפורטל: אלמנט עם data-shmira-next בתוך הכרטיס, ו-
//   <script src="https://asifbenish-tech.github.io/gordon-timetable/shmira_next.js" defer></script>
// הפורטל ולוח המערכות על אותו דומיין, ולכן מי שנכנס עם ת"ז ללוח המערכות או ללוח השמירות
// מזוהה גם כאן (localStorage "gordon_auth" = גיבוב, לא ת"ז). מי שלא נכנס רואה הזמנה להיכנס.
(function () {
  "use strict";
  var me = document.currentScript, BASE = new URL(".", me ? me.src : location.href).href;
  var DAYS = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי"];
  function ls(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function getJSON(u) { return fetch(BASE + u + (u.indexOf("?") < 0 ? "?" : "&") + "v=" + Date.now(), {cache: "no-store"}).then(function (r) { return r.json(); }); }
  function loadScript(u) { return new Promise(function (res, rej) { var s = document.createElement("script"); s.src = BASE + u + "?v=" + Date.now(); s.onload = res; s.onerror = rej; document.head.appendChild(s); }); }
  function jsonp(api, ms) {
    return new Promise(function (res, rej) {
      var cb = "__sn" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7), s = document.createElement("script");
      var t = setTimeout(function () { done(); rej(new Error("timeout")); }, ms || 8000);
      function done() { try { delete window[cb]; } catch (e) { window[cb] = undefined; } s.remove(); clearTimeout(t); }
      window[cb] = function (d) { done(); res(d); };
      s.src = api + (api.indexOf("?") < 0 ? "?" : "&") + "callback=" + cb; s.onerror = function () { done(); rej(new Error("net")); };
      document.head.appendChild(s);
    });
  }
  function tStart(t) { var m = /(\d{1,2})[:.](\d{2})/.exec(t || ""); return m ? (+m[1]) * 60 + (+m[2]) : 0; }
  function nextDuty(B, name) {
    var L = [];
    (B.breaks || []).forEach(function (bk) {
      for (var d = 0; d < 6; d++) {
        if (!bk.days[d]) continue;
        var spots = [], w = {};
        (B.zones || []).forEach(function (z) {
          if (bk.zones.indexOf(z.id) < 0) return;
          var c = (B.a || {})[bk.id + "|" + z.id + "|" + d] || [];
          if (c.indexOf(name) >= 0) { spots.push(z.name); c.forEach(function (p) { if (p !== name) w[p] = 1; }); }
        });
        if (spots.length) L.push({d: d, time: bk.time, spots: spots, with: Object.keys(w)});
      }
    });
    var now = new Date(), td = now.getDay(), mins = now.getHours() * 60 + now.getMinutes();
    for (var i = 0; i < 7; i++) {
      var d = (td + i) % 7;
      var c = L.filter(function (x) { return x.d === d && (i > 0 || tStart(x.time) + 25 > mins); }).sort(function (a, b) { return tStart(a.time) - tStart(b.time); });
      if (c.length) return {x: c[0], when: i === 0 ? "היום" : i === 1 ? "מחר" : "ביום " + DAYS[d], total: L.length};
    }
    return {x: null, total: 0};
  }
  function show(el, txt, sub) {
    el.textContent = txt;
    if (sub) { var s = document.createElement("span"); s.style.cssText = "display:block;opacity:.75;font-size:.9em"; s.textContent = sub; el.appendChild(s); }
  }
  function run() {
    var els = document.querySelectorAll("[data-shmira-next]"); if (!els.length) return;
    var h = ls("gordon_auth");
    if (!h) { els.forEach(function (el) { show(el, "כניסה עם תעודת זהות - ותראו כאן מתי ואיפה אתם שומרים."); }); return; }
    loadScript("shmira_cfg.js").then(function () {
      var C = window.SHMIRA_CFG || {};
      var who = getJSON("access_map.json").then(function (a) {
        if (a[h]) return a[h];
        return C.USERS_API ? jsonp(C.USERS_API).then(function (d) { return d && d.ok && d.users ? d.users[h] : null; }) : null;
      });
      var board = (C.DUTY_API ? jsonp(C.DUTY_API).then(function (d) { return d && d.ok && d.board ? d.board : null; }).catch(function () { return null; }) : Promise.resolve(null))
        .then(function (b) { return b || getJSON("shmira_board.json"); });
      return Promise.all([who, board]).then(function (r) {
        var u = r[0], B = r[1];
        els.forEach(function (el) {
          if (!u) { show(el, "כניסה עם תעודת זהות - ותראו כאן מתי ואיפה אתם שומרים."); return; }
          var n = nextDuty(B, u.n), lab = C.LABEL || {};
          if (!n.x) { show(el, "אין לך שמירות בלוח הנוכחי."); return; }
          show(el, "השמירה הקרובה שלך: " + n.when + " " + n.x.time + " · " + n.x.spots.join(" + "),
            (n.x.with.length ? "יחד עם " + n.x.with.map(function (p) { return lab[p] || p; }).join(", ") + " · " : "") + n.total + " שמירות בשבוע");
        });
      });
    }).catch(function () { /* משאירים את הטקסט הקבוע של הכרטיס */ });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();
