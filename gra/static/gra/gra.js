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
  // Pikselowe ikonki są wyrenderowane na serwerze w <template id="ik-...">.
  var ikona = function (n) { var t = document.getElementById("ik-" + n); return t ? t.innerHTML : ""; };
  // Poziom rzadkości: ten sam podział co oceny po stronie serwera (punktacja.ocena).
  var poziom = function (p) { return p >= 85 ? 4 : p >= 60 ? 3 : p >= 35 ? 2 : p >= 15 ? 1 : 0; };
  var EMOJI = ["⬜", "🟩", "🟦", "🟪", "🟨"];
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

  // Plansza: jeden kafelek na pytanie, po odpowiedzi w kolorze rzadkości i z punktami.
  function board(obroc) {
    $("#board").innerHTML = Q.map(function (_, k) {
      var c = "", t = "";
      if (k < log.length) {
        c = log[k].ok ? "t" + poziom(log[k].p) : "zero";
        t = log[k].p;
        if (obroc && k === log.length - 1) c += " flip";
      } else if (k === i) c = "cur";
      return '<i class="' + c + '">' + t + "</i>";
    }).join("");
    $("#score").textContent = i >= 0 ? sc + " pkt" : "";
  }

  function liczOdZera(el, ile) {
    if (spokojnie || ile <= 0) { el.textContent = ile; return; }
    var t0 = null, czas = 700;
    function krok(t) {
      if (t0 === null) t0 = t;
      var k = Math.min(1, (t - t0) / czas);
      el.textContent = Math.round(ile * (1 - Math.pow(1 - k, 3)));
      if (k < 1) requestAnimationFrame(krok);
    }
    requestAnimationFrame(krok);
  }

  function toast(tekst) {
    var t = document.createElement("div");
    t.className = "toast"; t.setAttribute("role", "status"); t.textContent = tekst;
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 2200);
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
    v.innerHTML = '<div class="blad wejscie"><p class="pytanie">Nie udało się połączyć z serwerem.</p><p class="podtytul">Sprawdź połączenie i spróbuj ponownie.</p><button class="btn" id="retry">Spróbuj ponownie</button></div>';
    $("#retry").onclick = retry;
  }

  function start() {
    i = -1; Q = []; log = []; board();
    v.innerHTML = $("#start-tpl").innerHTML;
    v.querySelectorAll("[data-id]").forEach(function (b) {
      b.onclick = function () { play(b.dataset.id); };
    });
  }

  function play(id) {
    zid = id;
    v.innerHTML = '<div class="ladowanie">' + document.querySelector(".logo-px").outerHTML + "Losuję pytania…</div>";
    window.scrollTo(0, 0);
    api("/api/zestaw/" + id + "/").then(function (d) {
      Q = d.pytania; nazwa = d.zestaw; i = 0; sc = 0; log = [];
      ask();
    }).catch(function () { failure(function () { play(id); }); });
  }

  function etykieta() {
    return '<p class="etykieta"><b>' + e(Q[i].etykieta) + "</b><span>" + (i + 1) + "/" + Q.length + "</span></p>";
  }

  function ask() {
    board();
    v.innerHTML =
      '<div class="wejscie">' + etykieta() +
      '<h2 class="pytanie">' + e(Q[i].tresc) + "</h2>" +
      '<label class="sr" for="a">Twoja odpowiedź</label>' +
      '<input type="text" id="a" autocomplete="off" autocapitalize="sentences" maxlength="120" placeholder="Wpisz odpowiedź" enterkeyhint="go">' +
      '<div class="row"><button class="btn" id="ok">Sprawdź</button><button class="key duzy" id="skip">Nie wiem</button></div></div>';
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
    var okres = ostatnich(r.trend_dni), ik = "", tekst = "";
    if (!r.rozpoznano) return "";
    if (r.pierwszy) {
      ik = "gwiazda"; tekst = "<b>Odkrywasz niszę!</b> Nikt wcześniej nie podał tej odpowiedzi. Kolejni gracze dostaną za nią mniej punktów.";
    } else if (r.trend <= -3) {
      ik = "spada"; tekst = "W ciągu " + okres + " straciła <b>" + (-r.trend) + " pkt</b>: coraz więcej graczy na nią wpada" +
        (r.graczy_ostatnio ? " (w tym czasie " + graczy(r.graczy_ostatnio) + ")." : ".");
    } else if (r.trend >= 3) {
      ik = "rosnie"; tekst = "W ciągu " + okres + " zyskała <b>" + r.trend + " pkt</b>: na tle innych odpowiedzi gracze wybierają ją coraz rzadziej.";
    } else if (r.graczy_ostatnio) {
      ik = "ludzik"; tekst = "W ciągu " + okres + " " + (r.graczy_ostatnio === 1 ? "wybrał" : "wybrało") + " ją " + graczy(r.graczy_ostatnio) + ".";
    }
    return ik ? '<p class="trend">' + ikona(ik) + "<span>" + tekst + "</span></p>" : "";
  }

  function show(r, t) {
    board(true);
    var last = i >= Q.length - 1;
    var lv = poziom(r.punkty);
    var odp = r.rozpoznano ? e(r.nazwa) : (t ? "„" + e(t) + "”" : "Bez odpowiedzi");
    var meta = r.rozpoznano
      ? "Wybiera ją " + fmt(r.udzial_proc) + "% graczy."
      : (t ? "Tej odpowiedzi nie ma jeszcze w bazie, więc 0 punktów. Moderator ją sprawdzi." : "Tym razem 0 punktów.");
    var paski = "";
    for (var k = 0; k < 5; k++) paski += '<i class="' + (r.rozpoznano && k <= lv ? "on" : "") + '"></i>';
    v.innerHTML =
      '<div class="wejscie">' + etykieta() +
      '<p class="pytanie-male">' + e(Q[i].tresc) + "</p>" +
      '<div class="wynik ' + (r.rozpoznano ? "t" + lv : "bad") + '">' +
      '<div class="pkt" aria-hidden="true">' + (r.rozpoznano ? '<span class="plus">+</span>' : "") + '<span id="pkt">' + r.punkty + "</span><small>pkt</small></div>" +
      '<span class="sr">' + r.punkty + " punktów.</span>" +
      (r.rozpoznano ? '<div><p class="ocena">' + (lv >= 3 ? ikona("gwiazda") : "") + e(r.ocena) + "</p></div>" : "") +
      '<p class="odp">' + odp + "</p>" +
      (r.rozpoznano ? '<div class="rzadkosc" aria-hidden="true">' + paski + "</div>" : "") +
      '<p class="meta">' + meta + "</p></div>" +
      trend(r) +
      (r.rzadkie.length ? '<div class="hint">Rzadkie odpowiedzi, które też pasowały:<div class="chips">' + r.rzadkie.map(function (x) { return "<span>" + e(x) + "</span>"; }).join("") + "</div></div>" : "") +
      '<div class="row"><button class="btn szeroki" id="nx">' + (last ? "Zobacz wynik" : "Następne pytanie") + "</button></div></div>";
    if (r.rozpoznano) liczOdZera($("#pkt"), r.punkty);
    $("#nx").onclick = function () { i++; if (last) end(); else ask(); };
    setTimeout(function () { var n = $("#nx"); if (n) n.focus({ preventScroll: true }); }, 60);
  }

  function udostepnij(maks) {
    var siatka = log.map(function (l) { return l.ok ? EMOJI[poziom(l.p)] : "⬛"; }).join("");
    var tekst = "Lubelska Nisza · " + nazwa + "\n" + sc + "/" + maks + " pkt\n" + siatka + "\n" + location.origin + "/";
    if (navigator.share && window.matchMedia("(pointer: coarse)").matches) {
      navigator.share({ text: tekst }).catch(function () {});
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(tekst).then(function () { toast("Skopiowano wynik do schowka"); }, function () { window.prompt("Skopiuj wynik:", tekst); });
    } else {
      window.prompt("Skopiuj wynik:", tekst);
    }
  }

  function end() {
    i = Q.length; board();
    var maks = Q.length * 100, u = sc / maks;
    var r = u < 0.17 ? ["Dopiero odkrywasz region", "Zaczęło się od najpopularniejszych odpowiedzi. Spróbuj zejść z utartych szlaków."]
      : u < 0.36 ? ["Lubelski wędrowiec", "Znasz region, ale najczęściej wybierasz to, co oczywiste."]
      : u < 0.57 ? ["Znawca regionu", "Wiesz sporo i nie boisz się mniej znanych miejsc."]
      : ["Mistrz niszy", "Znasz Lubelszczyznę od strony, o której milczą przewodniki."];
    var stary = rekord(sc);
    var rek = stary === null ? "" : sc > stary
      ? '<p class="rekord nowy">' + ikona("gwiazda") + "Nowy rekord! Poprzedni: " + stary + " pkt</p>"
      : '<p class="rekord">Twój rekord: ' + stary + " pkt</p>";
    v.innerHTML =
      '<div class="koniec wejscie">' +
      '<p class="etykieta"><b>Twój wynik</b><span>' + e(nazwa) + "</span></p>" +
      '<div class="suma" aria-hidden="true"><b id="suma">' + sc + "</b><span>/" + maks + "</span></div>" +
      '<p class="sr">' + sc + " punktów z " + maks + ".</p>" +
      '<h2 class="ranga">' + r[0] + '</h2><p class="mute">' + r[1] + "</p>" + rek +
      '<ul class="rec">' + log.map(function (l, k) {
        var kl = l.ok ? "t" + poziom(l.p) : "zero";
        return '<li><i class="' + kl + '">' + l.p + '</i><span><span class="k">' + e(Q[k].etykieta) + '</span><span class="a' + (l.ok ? "" : " x") + '">' + e(l.a) + "</span></span></li>";
      }).join("") + "</ul>" +
      '<button class="btn szeroki" id="share">Udostępnij wynik</button>' +
      '<div class="row"><button class="key duzy" id="again">Zagraj jeszcze raz</button><button class="key duzy" id="other">Inny zestaw</button></div></div>';
    liczOdZera($("#suma"), sc);
    $("#share").onclick = function () { udostepnij(maks); };
    $("#again").onclick = function () { play(zid); };
    $("#other").onclick = function () { start(); window.scrollTo(0, 0); };
    $("#share").focus({ preventScroll: true });
  }

  start();
})();
