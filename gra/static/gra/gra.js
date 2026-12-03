(function () {
  "use strict";
  var $ = function (s) { return document.querySelector(s); };
  var v = $("#view");
  var csrf = document.querySelector('meta[name="csrf-token"]').content;
  var spokojnie = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var e = function (s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  };
  var fmt = function (p) {
    return p < 0.1 ? "mniej niż 0,1" : "ok. " + p.toLocaleString("pl-PL", { maximumFractionDigits: 1 });
  };
  var ikona = function (id) { return '<svg aria-hidden="true"><use href="#i-' + id + '"/></svg>'; };
  // Poziom rzadkości: ten sam podział co oceny po stronie serwera (punktacja.ocena).
  var poziom = function (p) { return p >= 85 ? 4 : p >= 60 ? 3 : p >= 35 ? 2 : p >= 15 ? 1 : 0; };
  var ostatnich = function (d) { return d === 1 ? "ostatniej doby" : "ostatnich " + d + " dni"; };
  var graczy = function (n) { return n === 1 ? "1 gracz" : n + " graczy"; };

  var Q = [], i = -1, sc = 0, log = [], zid = null, nazwa = "";

  function api(url, body) {
    var opts = body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify(body)
    };
    return fetch(url, opts).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    });
  }

  function bar() {
    $("#bar").innerHTML = Q.map(function (_, k) {
      var c = "";
      if (k < log.length) c = log[k].ok ? "t" + poziom(log[k].p) : "zero";
      else if (k === i) c = "cur";
      return '<i class="' + c + '"></i>';
    }).join("");
    $("#score").textContent = i >= 0 ? sc + " pkt" : "";
  }

  function liczOdZera(el, ile, przedrostek) {
    if (spokojnie || ile <= 0) { el.textContent = przedrostek + ile; return; }
    var t0 = null, czas = 750;
    function krok(t) {
      if (t0 === null) t0 = t;
      var k = Math.min(1, (t - t0) / czas);
      el.textContent = przedrostek + Math.round(ile * (1 - Math.pow(1 - k, 3)));
      if (k < 1) requestAnimationFrame(krok);
    }
    requestAnimationFrame(krok);
  }

  function rekord(wynik) {
    var klucz = "nisza-rekord-" + zid, stary = null;
    try {
      stary = parseInt(localStorage.getItem(klucz), 10);
      if (isNaN(stary)) stary = null;
      if (stary === null || wynik > stary) localStorage.setItem(klucz, wynik);
    } catch (err) { return null; }
    return stary;
  }

  function failure(retry) {
    v.innerHTML = '<div class="card enter"><h2>Nie udało się połączyć z serwerem.</h2><p class="mute">Sprawdź połączenie i spróbuj ponownie.</p><button class="btn" id="retry">Spróbuj ponownie</button></div>';
    $("#retry").onclick = retry;
  }

  function start() {
    i = -1; Q = []; log = []; bar();
    v.innerHTML = $("#start-tpl").innerHTML;
    v.querySelectorAll("[data-id]").forEach(function (b) {
      b.onclick = function () { play(b.dataset.id); };
    });
  }

  function play(id) {
    zid = id;
    v.innerHTML = '<div class="loading"><svg aria-hidden="true"><use href="#i-rozeta"/></svg>Losuję pytania…</div>';
    window.scrollTo(0, 0);
    api("/api/zestaw/" + id + "/").then(function (d) {
      Q = d.pytania; nazwa = d.zestaw; i = 0; sc = 0; log = [];
      ask();
    }).catch(function () { failure(function () { play(id); }); });
  }

  function naglowek() {
    return '<div class="q-top"><span class="chip">' + e(Q[i].etykieta) + '</span><span class="q-num">' + (i + 1) + " / " + Q.length + "</span></div>";
  }

  function ask() {
    bar();
    v.innerHTML =
      '<div class="card enter">' + naglowek() +
      '<h2 class="q-text">' + e(Q[i].tresc) + "</h2>" +
      '<label class="sr" for="a">Twoja odpowiedź</label>' +
      '<input type="text" id="a" autocomplete="off" autocapitalize="sentences" maxlength="120" placeholder="Wpisz odpowiedź…" enterkeyhint="go">' +
      '<div class="row"><button class="btn" id="ok">Sprawdź ' + ikona("strzalka") + '</button><button class="lnk" id="skip">Nie wiem</button></div></div>';
    var a = $("#a");
    a.focus();
    $("#ok").onclick = function () { check(a.value); };
    $("#skip").onclick = function () { check(""); };
    a.onkeydown = function (ev) { if (ev.key === "Enter") check(a.value); };
  }

  function check(t) {
    t = t.trim();
    v.querySelectorAll("button").forEach(function (b) { b.disabled = true; });
    api("/api/odpowiedz/", { pytanie: Q[i].id, tekst: t }).then(function (r) {
      sc += r.punkty;
      log.push({ a: r.rozpoznano ? r.nazwa : (t || "brak odpowiedzi"), p: r.punkty, ok: r.rozpoznano });
      show(r, t);
    }).catch(function () { failure(function () { ask(); }); });
  }

  // Jak zmienia się wartość odpowiedzi w czasie: na tę informację gracz patrzy po każdej odpowiedzi.
  function trend(r) {
    var okres = ostatnich(r.trend_dni), w = "", tekst = "";
    if (!r.rozpoznano) return "";
    if (r.pierwszy) {
      w = "new"; tekst = "<b>Odkrywasz niszę!</b> Nikt wcześniej nie podał tej odpowiedzi. Kolejni gracze dostaną za nią mniej punktów.";
    } else if (r.trend <= -3) {
      w = "down"; tekst = "W ciągu " + okres + " straciła <b>" + (-r.trend) + " pkt</b>: coraz więcej graczy na nią wpada" +
        (r.graczy_ostatnio ? " (w tym czasie " + graczy(r.graczy_ostatnio) + ")." : ".");
    } else if (r.trend >= 3) {
      w = "up"; tekst = "W ciągu " + okres + " zyskała <b>" + r.trend + " pkt</b>: na tle innych odpowiedzi gracze wybierają ją coraz rzadziej.";
    } else if (r.graczy_ostatnio) {
      w = "info"; tekst = "W ciągu " + okres + " " + (r.graczy_ostatnio === 1 ? "wybrał" : "wybrało") + " ją " + graczy(r.graczy_ostatnio) + ".";
    }
    if (!w) return "";
    var ik = { "new": "iskra", down: "spada", up: "rosnie", info: "ludzie" }[w];
    return '<p class="trend ' + w + '">' + ikona(ik) + "<span>" + tekst + "</span></p>";
  }

  function show(r, t) {
    bar();
    var last = i >= Q.length - 1;
    var odp = r.rozpoznano ? e(r.nazwa) : (t ? "Nie rozpoznaję: „" + e(t) + "”" : "Bez odpowiedzi");
    var meta = r.rozpoznano
      ? "Wybiera ją " + fmt(r.udzial_proc) + "% graczy."
      : (t ? "Tej odpowiedzi nie ma jeszcze w bazie, więc 0 punktów. Moderator ją sprawdzi." : "Tym razem 0 punktów.");
    var lv = poziom(r.punkty);
    var klasa = r.rozpoznano ? "t" + lv : "bad";
    v.innerHTML =
      '<div class="card enter res ' + klasa + '">' + naglowek() +
      '<p class="q-mini">' + e(Q[i].tresc) + "</p>" +
      '<div class="res-head"><div class="pts" aria-hidden="true">' + (r.rozpoznano ? '<span class="plus">+</span>' : "") + '<span id="pkt">' + r.punkty + "</span><small>pkt</small></div>" +
      (r.rozpoznano ? '<span class="badge">' + (lv >= 3 ? ikona("iskra") : "") + e(r.ocena) + "</span>" : "") + "</div>" +
      '<span class="sr">' + r.punkty + " punktów.</span>" +
      '<p class="ans">' + odp + "</p>" +
      '<p class="meta">' + meta + "</p>" +
      '<div class="meter" style="--p:' + r.punkty + '%"><i></i></div>' +
      '<div class="ends"><span>oczywista</span><span>perełka</span></div>' +
      trend(r) +
      (r.rzadkie.length ? '<div class="hint">Rzadkie odpowiedzi, które też pasowały:<div class="chips">' + r.rzadkie.map(function (x) { return "<span>" + e(x) + "</span>"; }).join("") + "</div></div>" : "") +
      '<button class="btn" id="nx">' + (last ? "Zobacz wynik" : "Następne pytanie") + " " + ikona("strzalka") + "</button></div>";
    if (r.rozpoznano) liczOdZera($("#pkt"), r.punkty, "");
    $("#nx").onclick = function () { i++; if (last) end(); else ask(); };
    setTimeout(function () { var n = $("#nx"); if (n) n.focus({ preventScroll: true }); }, 60);
  }

  function end() {
    i = Q.length; bar();
    var maks = Q.length * 100, u = sc / maks;
    var r = u < 0.17 ? ["Dopiero odkrywasz region", "Zaczęło się od najpopularniejszych odpowiedzi. Spróbuj zejść z utartych szlaków."]
      : u < 0.36 ? ["Lubelski wędrowiec", "Znasz region, ale najczęściej wybierasz to, co oczywiste."]
      : u < 0.57 ? ["Znawca regionu", "Wiesz sporo i nie boisz się mniej znanych miejsc."]
      : ["Mistrz niszy", "Znasz Lubelszczyznę od strony, o której milczą przewodniki."];
    var stary = rekord(sc);
    var rek = stary === null ? "" : sc > stary
      ? '<p class="rekord nowy">' + ikona("iskra") + "Nowy rekord! Poprzedni: " + stary + " pkt</p>"
      : '<p class="rekord">Twój rekord w tym zestawie: ' + stary + " pkt</p>";
    var obwod = 2 * Math.PI * 80;
    v.innerHTML =
      '<div class="card enter end">' +
      '<p class="eyebrow">Twój wynik · ' + e(nazwa) + "</p>" +
      '<div class="ring"><svg viewBox="0 0 190 190" aria-hidden="true"><defs><linearGradient id="ring-g" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0" style="stop-color:var(--t2)"/><stop offset=".55" style="stop-color:var(--t3)"/><stop offset="1" style="stop-color:var(--t4)"/></linearGradient></defs>' +
      '<circle class="tor" cx="95" cy="95" r="80"/><circle class="luk" id="luk" cx="95" cy="95" r="80" stroke-dasharray="' + obwod.toFixed(1) + '" stroke-dashoffset="' + obwod.toFixed(1) + '"/></svg>' +
      '<div class="ring-in"><b id="suma" aria-hidden="true">' + sc + "</b><span>z " + maks + " pkt</span></div></div>" +
      '<p class="sr">' + sc + " punktów z " + maks + ".</p>" +
      rek +
      "<h2>" + r[0] + '</h2><p class="mute">' + r[1] + "</p>" +
      '<ul class="rec">' + log.map(function (l, k) {
        var kl = l.ok ? "t" + poziom(l.p) : "";
        return '<li class="' + kl + '"><span><span class="k">' + e(Q[k].etykieta) + '</span><span class="a' + (l.ok ? "" : " x") + '">' + e(l.a) + "</span></span>" +
          '<span class="mini"><i style="width:' + l.p + '%"></i></span><b>' + l.p + "</b></li>";
      }).join("") + "</ul>" +
      '<div class="row"><button class="btn" id="again">Zagraj jeszcze raz</button><button class="lnk" id="other">Wybierz inny zestaw</button></div></div>';
    liczOdZera($("#suma"), sc, "");
    var luk = $("#luk");
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { luk.style.strokeDashoffset = (obwod * (1 - Math.min(1, u))).toFixed(1); });
    });
    $("#again").onclick = function () { play(zid); };
    $("#other").onclick = function () { start(); window.scrollTo(0, 0); };
    $("#again").focus({ preventScroll: true });
  }

  start();
})();
