(function () {
  "use strict";
  // Etykietka z nazwą zabytku po najechaniu na pikselowy obrazek (elementy z data-nazwa).
  var tip = document.createElement("div");
  tip.className = "etykietka";
  tip.setAttribute("aria-hidden", "true");
  document.body.appendChild(tip);
  var ukryj = function () { tip.classList.remove("on"); };
  document.addEventListener("pointerover", function (ev) {
    var el = ev.target.closest && ev.target.closest("[data-nazwa]");
    if (!el) { ukryj(); return; }
    var r = el.getBoundingClientRect();
    tip.textContent = el.getAttribute("data-nazwa");
    // Środek nad obrazkiem, ale nie poza krawędzią ekranu (ważne na wąskich telefonach).
    var pol = tip.offsetWidth / 2 + 6;
    var srodek = r.left + r.width / 2;
    var x = Math.min(Math.max(srodek, pol), document.documentElement.clientWidth - pol);
    tip.style.setProperty("--strzalka", Math.round(srodek - x) + "px");
    tip.style.left = Math.round(x + window.scrollX) + "px";
    tip.style.top = Math.round(r.top + window.scrollY) + "px";
    tip.classList.add("on");
  });
  document.addEventListener("pointerout", function (ev) { if (!ev.relatedTarget) ukryj(); });
  window.addEventListener("scroll", ukryj, { passive: true });

  // Okno "Jak grać": otwierają je wszystkie przyciski z atrybutem data-jak (także te dodane później).
  var dlg = document.getElementById("jak");
  if (!dlg || typeof dlg.showModal !== "function") return;
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-jak]");
    if (b) { ev.preventDefault(); dlg.showModal(); }
  });
  // Kliknięcie w tło zamyka okno.
  dlg.addEventListener("click", function (ev) {
    if (ev.target === dlg) dlg.close();
  });
})();
