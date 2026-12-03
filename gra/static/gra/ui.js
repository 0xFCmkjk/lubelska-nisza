(function () {
  "use strict";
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
