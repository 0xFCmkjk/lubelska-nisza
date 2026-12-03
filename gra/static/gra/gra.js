(function () {
  "use strict";
  var $ = function (s) { return document.querySelector(s); };
  var v = $("#view");
  var csrf = document.querySelector('meta[name="csrf-token"]').content;
  var e = function (s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  };
  var fmt = function (p) {
    return p < 0.1 ? "mniej niż 0,1" : p.toLocaleString("pl-PL", { maximumFractionDigits: 1 });
  };

  var Q = [], i = -1, sc = 0, log = [];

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
      return '<i class="' + (k < i ? "on" : k === i ? "cur" : "") + '"></i>';
    }).join("");
    $("#score").textContent = i >= 0 ? sc + " pkt" : "";
  }

  function failure(retry) {
    v.innerHTML = '<h2>Nie udało się połączyć z serwerem.</h2><p class="mute">Sprawdź połączenie i spróbuj ponownie.</p><button class="btn" id="retry">Spróbuj ponownie</button>';
    $("#retry").onclick = retry;
  }

  function start() {
    i = -1; Q = []; bar();
    v.innerHTML = $("#start-tpl").innerHTML;
    v.querySelectorAll("[data-id]").forEach(function (b) {
      b.onclick = function () { play(b.dataset.id); };
    });
  }

  function play(id) {
    v.innerHTML = '<p class="mute">Losuję pytania…</p>';
    api("/api/zestaw/" + id + "/").then(function (d) {
      Q = d.pytania; i = 0; sc = 0; log = [];
      ask();
    }).catch(function () { failure(function () { play(id); }); });
  }

  function ask() {
    bar();
    v.innerHTML =
      '<p class="sub">Pytanie ' + (i + 1) + " z " + Q.length + "</p>" +
      "<h2>" + e(Q[i].tresc) + "</h2>" +
      '<label class="sr" for="a">Twoja odpowiedź</label>' +
      '<input type="text" id="a" autocomplete="off" maxlength="120" placeholder="Wpisz odpowiedź…">' +
      '<div class="row"><button class="btn" id="ok">Sprawdź</button><button class="lnk" id="skip">Nie wiem</button></div>';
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
      log.push({ a: r.rozpoznano ? r.nazwa : (t || "brak odpowiedzi"), p: r.punkty });
      show(r, t);
    }).catch(function () { failure(function () { ask(); }); });
  }

  function show(r, t) {
    bar();
    var last = i >= Q.length - 1;
    var odp = r.rozpoznano ? e(r.nazwa) : (t ? "Nie rozpoznaję: „" + e(t) + "”" : "Bez odpowiedzi");
    var meta = r.rozpoznano
      ? e(r.ocena) + ". Wybiera ją ok. " + fmt(r.udzial_proc) + "% graczy."
      : "Tej odpowiedzi nie ma w bazie, więc 0 punktów.";
    v.innerHTML =
      '<p class="sub">Pytanie ' + (i + 1) + " z " + Q.length + "</p>" +
      "<h2>" + e(Q[i].tresc) + "</h2>" +
      '<div class="' + (r.rozpoznano ? "" : "bad") + '">' +
      '<div class="pts">' + (r.rozpoznano ? "+" : "") + r.punkty + "<small>pkt</small></div>" +
      '<p class="ans">' + odp + "</p>" +
      '<p class="meta">' + meta + "</p></div>" +
      '<div class="meter"><i style="width:' + r.punkty + '%"></i></div>' +
      '<div class="ends"><span>oczywista</span><span>rzadka</span></div>' +
      (r.rzadkie.length ? '<p class="hint">Rzadkie odpowiedzi, które też pasowały: <b>' + r.rzadkie.map(e).join(", ") + "</b></p>" : "") +
      '<button class="btn" id="nx">' + (last ? "Zobacz wynik" : "Następne pytanie") + "</button>";
    $("#nx").onclick = function () { i++; if (last) end(); else ask(); };
    setTimeout(function () { var n = $("#nx"); if (n) n.focus(); }, 60);
  }

  function end() {
    i = Q.length; bar();
    var maks = Q.length * 100, u = sc / maks;
    var r = u < 0.17 ? ["Dopiero odkrywasz region", "Zaczęło się od najpopularniejszych odpowiedzi. Spróbuj zejść z utartych szlaków."]
      : u < 0.36 ? ["Lubelski wędrowiec", "Znasz region, ale najczęściej wybierasz to, co oczywiste."]
      : u < 0.57 ? ["Znawca regionu", "Wiesz sporo i nie boisz się mniej znanych miejsc."]
      : ["Mistrz niszy", "Znasz Lubelszczyznę od strony, o której milczą przewodniki."];
    v.innerHTML =
      '<p class="sub">Twój wynik</p>' +
      '<div class="pts">' + sc + "<small>z " + maks + "</small></div>" +
      "<h2>" + r[0] + "</h2><p class=\"mute\">" + r[1] + "</p>" +
      '<ul class="rec">' + log.map(function (l, k) {
        return '<li><span class="k">' + e(Q[k].etykieta) + "</span><span>" + e(l.a) + "</span><b>" + l.p + "</b></li>";
      }).join("") + "</ul>" +
      '<button class="btn" id="again">Zagraj jeszcze raz</button>';
    $("#again").onclick = start;
  }

  start();
})();
