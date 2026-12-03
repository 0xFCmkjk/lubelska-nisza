import csv
import io
import json
import tempfile
from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import piksele, uslugi
from .management.commands.import_baza import DOMYSLNY_PLIK
from .models import Odpowiedz, Pytanie, Zestaw, Zgloszenie
from .punktacja import licz_popularnosc
from .tekst import dopasuj, normalizuj

GOTOWE = Pytanie.Status.GOTOWE
ANKIETA = Pytanie.Status.ANKIETA
MIASTA = [("Lublin", 420), ("Zamość", 210), ("Lubartów", 40), ("Kurów", 2), ("Kock", 4)]


def pytanie(tresc="Podaj miasto", status=GOTOWE, odp=None, zestaw=None, etykieta="Miasto"):
    p = Pytanie.objects.create(etykieta=etykieta, tresc=tresc, status=status)
    if zestaw:
        p.zestawy.add(zestaw)
    for nazwa, waga, *reszta in odp or []:
        Odpowiedz.objects.create(pytanie=p, nazwa=nazwa, waga_startowa=waga, aliasy="\n".join(reszta[0]) if reszta else "")
    return p


def punkty(p):
    return {w.odpowiedz.nazwa: w.punkty for w in licz_popularnosc(p)}


def z_gry(p, nazwa, sesje, dni_temu=0):
    """Zapisuje odpowiedzi graczy (po jednej na sesję z listy), opcjonalnie cofnięte w czasie."""
    odp = p.odpowiedzi.get(nazwa=nazwa)
    nowe = Zgloszenie.objects.bulk_create(
        Zgloszenie(pytanie=p, tekst=nazwa, tekst_norm=normalizuj(nazwa), odpowiedz=odp, zrodlo="gra", sesja=s)
        for s in sesje
    )
    if dni_temu:
        Zgloszenie.objects.filter(pk__in=[z.pk for z in nowe]).update(
            utworzono=timezone.now() - timedelta(days=dni_temu)
        )


class BazaTestCase(TestCase):
    """Każdy test zapisuje eksporty do osobnego katalogu tymczasowego."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.eksport = Path(tmp.name)
        override = override_settings(EKSPORT_DIR=self.eksport)
        override.enable()
        self.addCleanup(override.disable)


class TekstTests(TestCase):
    def test_normalizacja(self):
        self.assertEqual(normalizuj("  Łuków! "), "lukow")
        self.assertEqual(normalizuj("Miasto Kurów"), "kurow")
        self.assertEqual(normalizuj("Powiat lubelski"), "lubelski")
        self.assertEqual(normalizuj("Rezerwat przyrody Szum"), "szum")
        self.assertEqual(normalizuj("rezerwat Jezioro Moszne"), "moszne")  # prefiksy po kolei
        self.assertEqual(normalizuj("Jezioro"), "jezioro")  # nigdy do pustego tekstu
        self.assertEqual(normalizuj("???"), "")

    def test_dopasowanie_bez_polskich_znakow_i_wielkosci_liter(self):
        p = pytanie(odp=MIASTA)
        self.assertEqual(dopasuj("kurow", p.odpowiedzi.all()).nazwa, "Kurów")
        self.assertEqual(dopasuj("LUBARTOW", p.odpowiedzi.all()).nazwa, "Lubartów")

    def test_krotkie_nazwy_wymagaja_dokladnego_zapisu(self):
        p = pytanie(odp=[("Lublin", 100), ("Kock", 4)])
        self.assertIsNone(dopasuj("Lubin", p.odpowiedzi.all()))  # inne miasto, nie literówka
        self.assertIsNone(dopasuj("Kok", p.odpowiedzi.all()))

    def test_literowki_w_dlugich_nazwach(self):
        p = pytanie(odp=[("Szczebrzeszyn", 12), ("Tomaszów Lubelski", 22)])
        self.assertEqual(dopasuj("Szczebrzeszin", p.odpowiedzi.all()).nazwa, "Szczebrzeszyn")
        self.assertEqual(dopasuj("tomaszow lubelsk", p.odpowiedzi.all()).nazwa, "Tomaszów Lubelski")

    def test_aliasy(self):
        p = pytanie(odp=[("Uniwersytet Marii Curie-Skłodowskiej", 460, ["UMCS", "Uniwersytet Marii Curie"])])
        self.assertEqual(dopasuj("umcs", p.odpowiedzi.all()).nazwa, "Uniwersytet Marii Curie-Skłodowskiej")

    def test_pusty_tekst(self):
        p = pytanie(odp=MIASTA)
        self.assertIsNone(dopasuj("", p.odpowiedzi.all()))


class PunktacjaTests(BazaTestCase):
    def test_im_rzadsza_odpowiedz_tym_wiecej_punktow(self):
        pk = punkty(pytanie(odp=MIASTA))
        self.assertGreater(pk["Kurów"], pk["Lubartów"])
        self.assertGreater(pk["Lubartów"], pk["Zamość"])
        self.assertGreater(pk["Zamość"], pk["Lublin"])
        self.assertEqual(pk["Lublin"], 5)  # najpopularniejsza dostaje minimum
        self.assertGreaterEqual(pk["Kurów"], 85)
        self.assertTrue(all(5 <= v <= 100 for v in pk.values()))

    def test_zgloszenia_z_ankiety_zmieniaja_ranking(self):
        p = pytanie(odp=MIASTA)
        przed = punkty(p)["Kurów"]
        kurow = p.odpowiedzi.get(nazwa="Kurów")
        Zgloszenie.objects.bulk_create(
            Zgloszenie(pytanie=p, tekst="Kurów", tekst_norm="kurow", odpowiedz=kurow, zrodlo="ankieta", sesja=f"s{i}")
            for i in range(500)
        )
        po = punkty(p)
        self.assertLess(po["Kurów"], przed)  # skoro wszyscy go wybierają, nie jest już rzadki
        self.assertEqual(po["Kurów"], 5)
        self.assertGreater(po["Lubartów"], po["Kurów"])

    def test_odpowiedzi_graczy_zmieniaja_punktacje(self):
        p = pytanie(odp=MIASTA)
        przed = punkty(p)
        z_gry(p, "Kurów", [f"g{i}" for i in range(40)])
        po = punkty(p)
        self.assertLess(po["Kurów"], przed["Kurów"])  # nisza odkryta przez graczy traci punkty
        self.assertGreater(po["Lubartów"], po["Kurów"])
        self.assertGreaterEqual(po["Lublin"], przed["Lublin"])

    def test_gracz_wazy_mniej_niz_ankietowany(self):
        p1, p2 = pytanie(tresc="A", odp=MIASTA), pytanie(tresc="B", odp=MIASTA)
        z_gry(p1, "Kurów", [f"g{i}" for i in range(20)])
        kurow = p2.odpowiedzi.get(nazwa="Kurów")
        for i in range(20):
            Zgloszenie.objects.create(pytanie=p2, tekst="Kurów", tekst_norm="kurow", odpowiedz=kurow, zrodlo="ankieta", sesja=f"a{i}")
        self.assertGreater(punkty(p1)["Kurów"], punkty(p2)["Kurów"])

    def test_gracz_liczy_sie_raz_dziennie(self):
        p1, p2 = pytanie(tresc="A", odp=MIASTA), pytanie(tresc="B", odp=MIASTA)
        z_gry(p1, "Kurów", ["ten-sam"] * 30)  # jeden gracz gra w kółko
        z_gry(p2, "Kurów", ["ten-sam"])
        self.assertEqual(punkty(p1), punkty(p2))
        wynik = {w.odpowiedz.nazwa: w for w in licz_popularnosc(p1)}["Kurów"]
        self.assertEqual(wynik.z_gry, 1)

    def test_ten_sam_gracz_w_inne_dni_liczy_sie_ponownie(self):
        p1, p2 = pytanie(tresc="A", odp=MIASTA), pytanie(tresc="B", odp=MIASTA)
        z_gry(p1, "Kurów", ["ten-sam"])
        z_gry(p1, "Kurów", ["ten-sam"], dni_temu=1)
        z_gry(p2, "Kurów", ["ten-sam"])
        self.assertLess(punkty(p1)["Kurów"], punkty(p2)["Kurów"])

    def test_glos_gracza_slabnie_z_czasem(self):
        swieze, stare, bardzo_stare = (pytanie(tresc=t, odp=MIASTA) for t in "ABC")
        sesje = [f"g{i}" for i in range(30)]
        z_gry(swieze, "Kurów", sesje)
        z_gry(stare, "Kurów", sesje, dni_temu=30)
        z_gry(bardzo_stare, "Kurów", sesje, dni_temu=365)
        bazowe = punkty(pytanie(tresc="D", odp=MIASTA))["Kurów"]
        self.assertLess(punkty(swieze)["Kurów"], punkty(stare)["Kurów"])
        self.assertLess(punkty(stare)["Kurów"], punkty(bardzo_stare)["Kurów"])
        self.assertLessEqual(bazowe - punkty(bardzo_stare)["Kurów"], 1)  # po roku nisza prawie wróciła

    def test_bez_poltrwania_glos_nie_slabnie(self):
        swieze, stare = pytanie(tresc="A", odp=MIASTA), pytanie(tresc="B", odp=MIASTA)
        z_gry(swieze, "Kurów", ["g1", "g2", "g3"])
        z_gry(stare, "Kurów", ["g1", "g2", "g3"], dni_temu=200)
        with override_settings(POLTRWANIE_GRY_DNI=0):
            self.assertEqual(punkty(swieze), punkty(stare))

    def test_waga_gry_zero_wylacza_wplyw_gry(self):
        p = pytanie(odp=MIASTA)
        przed = punkty(p)
        z_gry(p, "Kurów", [f"g{i}" for i in range(100)])
        with override_settings(WAGA_GRY=0):
            self.assertEqual(punkty(p), przed)

    def test_trend_pokazuje_zmiane_w_ostatnich_dniach(self):
        p = pytanie(odp=MIASTA)
        przed = punkty(p)["Kurów"]
        z_gry(p, "Kurów", [f"g{i}" for i in range(10)], dni_temu=2)
        z_gry(p, "Kurów", [f"h{i}" for i in range(5)], dni_temu=20)
        w = {w.odpowiedz.nazwa: w for w in licz_popularnosc(p)}["Kurów"]
        self.assertEqual(w.z_gry, 15)
        self.assertEqual(w.z_gry_ostatnio, 10)
        self.assertLess(w.trend, 0)
        self.assertEqual(w.punkty - w.trend, w.punkty_wczesniej)
        self.assertLess(w.punkty_wczesniej, przed)  # zgłoszenia sprzed 20 dni liczyły się już tydzień temu

    def test_punktacja_na_wybrany_dzien(self):
        p = pytanie(odp=MIASTA)
        przed = punkty(p)
        z_gry(p, "Kurów", [f"g{i}" for i in range(30)])
        wczoraj = timezone.localdate() - timedelta(days=1)
        self.assertEqual({w.odpowiedz.nazwa: w.punkty for w in licz_popularnosc(p, dzien=wczoraj)}, przed)

    def test_brak_danych_daje_srodek_skali(self):
        p = pytanie(odp=[("A", 0), ("B", 0), ("C", 0)])
        self.assertEqual(set(punkty(p).values()), {50})

    def test_bez_wag_startowych_licza_sie_tylko_zgloszenia(self):
        p = pytanie(odp=[("A", 0), ("B", 0), ("C", 0)])
        a = p.odpowiedzi.get(nazwa="A")
        b = p.odpowiedzi.get(nazwa="B")
        for i in range(9):
            Zgloszenie.objects.create(pytanie=p, tekst="A", tekst_norm="a", odpowiedz=a, zrodlo="ankieta", sesja=f"a{i}")
        Zgloszenie.objects.create(pytanie=p, tekst="B", tekst_norm="b", odpowiedz=b, zrodlo="ankieta", sesja="b0")
        pk = punkty(p)
        self.assertEqual(pk["A"], 5)
        self.assertGreater(pk["B"], pk["A"])
        self.assertEqual(pk["C"], 100)  # nikt jej nie podał


class GraApiTests(BazaTestCase):
    def setUp(self):
        super().setUp()
        self.zestaw = Zestaw.objects.create(nazwa="Podstawowy", opis="Opis")
        for k in range(8):
            pytanie(tresc=f"Pytanie {k}", odp=MIASTA, zestaw=self.zestaw)
        pytanie(tresc="Pytanie prototypowe", status=ANKIETA, odp=MIASTA, zestaw=self.zestaw)
        pytanie(tresc="Za mało odpowiedzi", odp=MIASTA[:2], zestaw=self.zestaw)
        self.c = Client()

    def test_strona_startowa_pokazuje_gotowy_zestaw(self):
        r = self.c.get(reverse("gra:start"))
        self.assertContains(r, "Podstawowy")

    def test_zestaw_bez_dosc_pytan_jest_ukryty(self):
        Zestaw.objects.create(nazwa="Pusty")
        self.assertNotContains(self.c.get(reverse("gra:start")), "Pusty")

    def test_losowanie_pytan(self):
        r = self.c.get(reverse("gra:api_zestaw", args=[self.zestaw.pk]))
        d = r.json()
        self.assertEqual(len(d["pytania"]), 7)
        tresci = {p["tresc"] for p in d["pytania"]}
        self.assertNotIn("Pytanie prototypowe", tresci)
        self.assertNotIn("Za mało odpowiedzi", tresci)
        self.assertNotIn("odpowiedzi", r.content.decode())  # żadnych odpowiedzi w odpowiedzi serwera

    def test_zestaw_ukryty_zwraca_404(self):
        z = Zestaw.objects.create(nazwa="Pusty")
        self.assertEqual(self.c.get(reverse("gra:api_zestaw", args=[z.pk])).status_code, 404)

    def _odpowiedz(self, p, tekst):
        return self.c.post(
            reverse("gra:api_odpowiedz"), json.dumps({"pytanie": p.pk, "tekst": tekst}), content_type="application/json"
        )

    def test_rozpoznana_odpowiedz(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        d = self._odpowiedz(p, "kurow").json()
        self.assertTrue(d["rozpoznano"])
        self.assertEqual(d["nazwa"], "Kurów")
        self.assertGreaterEqual(d["punkty"], 85)
        self.assertEqual(len(d["rzadkie"]), 3)
        self.assertNotIn("Kurów", d["rzadkie"])
        z = Zgloszenie.objects.get()
        self.assertEqual((z.zrodlo, z.odpowiedz.nazwa), ("gra", "Kurów"))

    def test_odpowiedz_gracza_zmienia_punkty_kolejnych_graczy(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        pierwszy = self._odpowiedz(p, "Kurów").json()
        self.assertTrue(pierwszy["pierwszy"])
        self.assertEqual(pierwszy["trend"], 0)
        for _ in range(15):
            self.c = Client()  # kolejni gracze
            ostatni = self._odpowiedz(p, "Kurów").json()
        self.assertFalse(ostatni["pierwszy"])
        self.assertLess(ostatni["punkty"], pierwszy["punkty"])
        self.assertEqual(ostatni["graczy_ostatnio"], 15)  # bez tego, który właśnie odpowiada
        self.assertLess(ostatni["trend"], 0)
        self.assertEqual(ostatni["trend_dni"], 7)

    def test_ponowna_gra_nie_podbija_popularnosci(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        pierwszy = self._odpowiedz(p, "Kurów").json()
        drugi = self._odpowiedz(p, "Kurów").json()
        trzeci = self._odpowiedz(p, "Kurów").json()
        self.assertFalse(drugi["pierwszy"])
        self.assertEqual(drugi["punkty"], trzeci["punkty"])  # ten sam gracz liczy się raz dziennie
        self.assertLess(drugi["punkty"], pierwszy["punkty"])

    def test_odpowiedz_z_gry_odswieza_plik_z_baza(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        self._odpowiedz(p, "Kurów")
        dane = json.loads((self.eksport / "baza.json").read_text(encoding="utf-8"))
        pyt = next(x for x in dane["pytania"] if x["tresc"] == "Pytanie 0")
        self.assertEqual(pyt["liczba_zgloszen_z_gry"], 1)
        self.assertEqual({o["nazwa"]: o["z_gry"] for o in pyt["odpowiedzi"]}["Kurów"], 1)

    def test_strona_startowa_pokazuje_aktywnosc_graczy(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        self._odpowiedz(p, "Kurów")
        self._odpowiedz(p, "Lublin")
        r = self.c.get(reverse("gra:start"))
        self.assertEqual(r.context["odpowiedzi_graczy"], 2)

    def test_popularna_odpowiedz_daje_malo_punktow(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        self.assertEqual(self._odpowiedz(p, "Lublin").json()["punkty"], 5)

    def test_nierozpoznana_odpowiedz_jest_zapisana_do_moderacji(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        d = self._odpowiedz(p, "Kamionka").json()
        self.assertFalse(d["rozpoznano"])
        self.assertEqual(d["punkty"], 0)
        z = Zgloszenie.objects.get()
        self.assertIsNone(z.odpowiedz)
        self.assertEqual(z.tekst, "Kamionka")

    def test_nie_wiem_nie_zapisuje_zgloszenia(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        self.assertEqual(self._odpowiedz(p, "").json()["punkty"], 0)
        self.assertEqual(Zgloszenie.objects.count(), 0)

    def test_bledne_zapytania(self):
        p = Pytanie.objects.get(tresc="Pytanie 0")
        url = reverse("gra:api_odpowiedz")
        self.assertEqual(self.c.get(url).status_code, 405)
        self.assertEqual(self.c.post(url, "to nie json", content_type="application/json").status_code, 400)
        self.assertEqual(self.c.post(url, json.dumps({"pytanie": "x"}), content_type="application/json").status_code, 400)
        proto = Pytanie.objects.get(tresc="Pytanie prototypowe")
        self.assertEqual(self._odpowiedz(proto, "Lublin").status_code, 404)  # prototyp nie jest dostępny w grze
        self.assertEqual(self._odpowiedz(p, "Lublin").status_code, 200)

    def test_csrf_jest_egzekwowany(self):
        c = Client(enforce_csrf_checks=True)
        p = Pytanie.objects.get(tresc="Pytanie 0")
        r = c.post(reverse("gra:api_odpowiedz"), json.dumps({"pytanie": p.pk, "tekst": "x"}), content_type="application/json")
        self.assertEqual(r.status_code, 403)


class AnkietaTests(BazaTestCase):
    def setUp(self):
        super().setUp()
        self.p1 = pytanie(tresc="Pierwsze pytanie", status=ANKIETA, etykieta="Pierwsze")
        self.p2 = pytanie(tresc="Drugie pytanie", status=ANKIETA, etykieta="Drugie")
        self.gra = pytanie(tresc="Pytanie z gry", odp=MIASTA)
        self.url = reverse("gra:ankieta")
        self.c = Client()

    def test_pokazuje_tylko_pytania_ankietowe(self):
        r = self.c.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Pytanie z gry")
        self.assertContains(r, "zostało 2 pytania")

    def test_odpowiedz_jest_zapisana_i_pytanie_znika(self):
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "  Kamionka  "})
        z = Zgloszenie.objects.get()
        self.assertEqual((z.pytanie, z.tekst, z.tekst_norm, z.zrodlo), (self.p1, "Kamionka", "kamionka", "ankieta"))
        self.assertTrue(z.sesja)
        r = self.c.get(self.url)
        self.assertNotContains(r, "Pierwsze pytanie")
        self.assertContains(r, "Drugie pytanie")
        self.assertContains(r, "zostało 1 pytanie")

    def test_druga_odpowiedz_z_tej_samej_sesji_jest_ignorowana(self):
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "A"})
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "B"})
        self.assertEqual(list(Zgloszenie.objects.values_list("tekst", flat=True)), ["A"])

    def test_rozne_sesje_licza_sie_osobno(self):
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "A"})
        Client().post(self.url, {"pytanie": self.p1.pk, "tekst": "A"})
        self.assertEqual(Zgloszenie.objects.count(), 2)

    def test_pominiecie(self):
        self.c.post(self.url, {"pytanie": self.p1.pk, "pomin": "1"})
        self.assertEqual(Zgloszenie.objects.count(), 0)
        self.assertNotContains(self.c.get(self.url), "Pierwsze pytanie")

    def test_pusta_odpowiedz_jest_odrzucona(self):
        r = self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "  ?? "}, follow=True)
        self.assertEqual(Zgloszenie.objects.count(), 0)
        self.assertContains(r, "Wpisz odpowiedź")

    def test_po_ostatnim_pytaniu_dziekujemy(self):
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "A"})
        self.c.post(self.url, {"pytanie": self.p2.pk, "tekst": "B"})
        r = self.c.get(self.url)
        self.assertContains(r, "Dziękujemy!")
        self.assertContains(r, "Odpowiedziałeś na 2 pytania")

    def test_pytanie_spoza_ankiety_jest_ignorowane(self):
        self.c.post(self.url, {"pytanie": self.gra.pk, "tekst": "Kurów"})
        self.assertEqual(Zgloszenie.objects.count(), 0)

    def test_odpowiedz_jest_od_razu_dopasowana_do_zatwierdzonej(self):
        Odpowiedz.objects.create(pytanie=self.p1, nazwa="Kamionka")
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "kamionka"})
        self.assertEqual(Zgloszenie.objects.get().odpowiedz.nazwa, "Kamionka")

    def test_zapis_pliku_z_baza(self):
        self.c.post(self.url, {"pytanie": self.p1.pk, "tekst": "Kamionka"})
        dane = json.loads((self.eksport / "baza.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {p["tresc"]: p["liczba_zgloszen"] for p in dane["pytania"]}["Pierwsze pytanie"], 1
        )

    def test_brak_pytan(self):
        Pytanie.objects.filter(status=ANKIETA).delete()
        self.assertContains(self.c.get(self.url), "Na razie brak pytań")


class PanelTests(BazaTestCase):
    def setUp(self):
        super().setUp()
        self.p = pytanie(tresc="Miasto na L", status=ANKIETA, odp=[("Lublin", 0)])
        self.c = Client()
        U = get_user_model()
        self.admin = U.objects.create_user("mod", password="x", is_staff=True, is_superuser=True)
        self.zwykly = U.objects.create_user("gosc", password="x")
        for i, t in enumerate(["Kamionka", "kamionka", "Kamionka", "Łęczna", "lublin"]):
            Zgloszenie.objects.create(
                pytanie=self.p, tekst=t, tekst_norm=normalizuj(t), zrodlo="ankieta", sesja=f"s{i}",
                odpowiedz=dopasuj(t, self.p.odpowiedzi.all()),
            )
        self.url = reverse("gra:panel_pytanie", args=[self.p.pk])

    def test_dostep_tylko_dla_moderatora(self):
        for url in (reverse("gra:panel"), self.url, reverse("gra:eksport_baza"), reverse("gra:eksport_zgloszenia")):
            r = Client().get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/admin/login/", r["Location"])
        self.c.force_login(self.zwykly)
        self.assertEqual(self.c.get(self.url).status_code, 302)
        self.c.force_login(self.admin)
        self.assertEqual(self.c.get(reverse("gra:panel")).status_code, 200)
        self.assertEqual(self.c.get(self.url).status_code, 200)

    def test_lista_do_zatwierdzenia_grupuje_zgloszenia(self):
        self.c.force_login(self.admin)
        r = self.c.get(self.url)
        nowe = r.context["nowe"]
        self.assertEqual([(g["tekst_norm"], g["ile"]) for g in nowe], [("kamionka", 3), ("leczna", 1)])
        self.assertEqual(r.context["nowych_razem"], 2)
        # jako przykład pokazujemy najczęstszy zapis, a przy remisie ten z polskimi znakami
        self.assertEqual([g["przyklad"] for g in nowe], ["Kamionka", "Łęczna"])

    def test_przyklad_preferuje_polskie_znaki_przy_remisie(self):
        Zgloszenie.objects.create(pytanie=self.p, tekst="Kurow", tekst_norm="kurow", zrodlo="ankieta", sesja="k1")
        Zgloszenie.objects.create(pytanie=self.p, tekst="Kurów", tekst_norm="kurow", zrodlo="ankieta", sesja="k2")
        self.c.force_login(self.admin)
        przyklady = {g["tekst_norm"]: g["przyklad"] for g in self.c.get(self.url).context["nowe"]}
        self.assertEqual(przyklady["kurow"], "Kurów")

    def test_dodanie_nowej_odpowiedzi_dopasowuje_zgloszenia(self):
        self.c.force_login(self.admin)
        self.c.post(self.url, {"akcja": "nowa", "grupa": "kamionka", "nazwa": "Kamionka"})
        kam = Odpowiedz.objects.get(pytanie=self.p, nazwa="Kamionka")
        self.assertEqual(Zgloszenie.objects.filter(odpowiedz=kam).count(), 3)
        wyniki = {w.odpowiedz.nazwa: w for w in licz_popularnosc(self.p)}
        self.assertEqual(wyniki["Kamionka"].liczba, 3)
        self.assertEqual(wyniki["Lublin"].liczba, 1)
        # plik z bazą został odświeżony
        dane = json.loads((self.eksport / "baza.json").read_text(encoding="utf-8"))
        odp = {o["nazwa"]: o["zgloszenia"] for p in dane["pytania"] for o in p["odpowiedzi"]}
        self.assertEqual(odp["Kamionka"], 3)

    def test_alias_dolacza_zgloszenia_do_istniejacej_odpowiedzi(self):
        self.c.force_login(self.admin)
        lublin = self.p.odpowiedzi.get(nazwa="Lublin")
        self.c.post(self.url, {"akcja": "alias", "grupa": "leczna", "odpowiedz": lublin.pk})
        lublin.refresh_from_db()
        self.assertIn("Łęczna", lublin.aliasy_lista())
        self.assertEqual(Zgloszenie.objects.get(tekst_norm="leczna").odpowiedz, lublin)

    def test_nowa_odpowiedz_podobna_do_istniejacej_staje_sie_aliasem(self):
        self.c.force_login(self.admin)
        self.c.post(self.url, {"akcja": "nowa", "grupa": "kamionka", "nazwa": "Lublin"})
        self.assertEqual(self.p.odpowiedzi.count(), 1)
        self.assertIn("Kamionka", self.p.odpowiedzi.get().aliasy_lista())

    def test_zmiana_statusu_i_zestawow(self):
        z = Zestaw.objects.create(nazwa="Nowy")
        self.c.force_login(self.admin)
        self.c.post(self.url, {"akcja": "ustawienia", "status": "gotowe", "zestawy": [z.pk]})
        self.p.refresh_from_db()
        self.assertEqual(self.p.status, GOTOWE)
        self.assertEqual(list(self.p.zestawy.all()), [z])

    def test_eksport_csv(self):
        self.c.force_login(self.admin)
        r = self.c.get(reverse("gra:eksport_zgloszenia"))
        tekst = r.content.decode("utf-8-sig")
        wiersze = list(csv.reader(io.StringIO(tekst), delimiter=";"))
        self.assertEqual(wiersze[0][:4], ["data", "zrodlo", "pytanie", "wpisany_tekst"])
        self.assertEqual(len(wiersze), 6)
        self.assertIn(["ankieta", "Miasto na L", "Łęczna", ""], [w[1:5] for w in wiersze])
        self.assertNotIn("s0", tekst)  # klucze sesji nie wyciekają

    def test_eksport_json(self):
        self.c.force_login(self.admin)
        d = json.loads(self.c.get(reverse("gra:eksport_baza")).content)
        self.assertEqual(d["wersja"], 1)
        self.assertEqual(d["pytania"][0]["tresc"], "Miasto na L")


class PikseleTests(TestCase):
    def test_obrazki_sa_poprawne(self):
        for nazwa, wiersze in piksele.OBRAZKI.items():
            self.assertEqual(len({len(w) for w in wiersze}), 1, f"{nazwa}: wiersze różnej długości")
            znaki = {z for w in wiersze for z in w} - {"."}
            self.assertLessEqual(znaki, set(piksele.PALETA), f"{nazwa}: znaki spoza palety")

    def test_svg(self):
        svg = piksele.obrazek("brama")
        self.assertTrue(svg.startswith('<svg class="px"'))
        self.assertIn('aria-label="Brama Krakowska w Lublinie"', svg)
        self.assertIn('shape-rendering="crispEdges"', svg)
        self.assertIn('aria-hidden="true"', piksele.obrazek("gwiazda", "ik", ""))
        panorama = piksele.panorama()
        for nazwa, x, y in piksele.PANORAMA:
            w, h = piksele.rozmiar(nazwa)
            self.assertLessEqual(x + w, piksele.PANORAMA_SZER, nazwa)
            self.assertLessEqual(y + h, piksele.PANORAMA_WYS, nazwa)
        self.assertIn("Ratusz w Zamościu", panorama)
        # każdy zabytek ma własną grupę z nazwą do etykietki po najechaniu
        for podpis in piksele.PODPISY.values():
            self.assertIn(f'data-nazwa="{podpis}"', panorama)
        self.assertIn('data-nazwa="Brama Krakowska w Lublinie"', svg)
        self.assertNotIn("data-nazwa", piksele.obrazek("drzewo"))

    def test_strona_startowa_ma_panorame(self):
        r = Client().get(reverse("gra:start"))
        self.assertContains(r, 'class="px pano-svg"')
        self.assertContains(r, 'id="jak"')  # okno z zasadami


def dane_startowe():
    return json.loads(DOMYSLNY_PLIK.read_text(encoding="utf-8"))


class DaneTests(BazaTestCase):
    def setUp(self):
        super().setUp()
        dane = dane_startowe()
        do_bazy = [p for p in dane["pytania"] if not p.get("tylko_istniejace")]
        self.liczba_pytan = len(do_bazy)
        self.liczba_gotowych = sum(p["status"] == "gotowe" for p in do_bazy)
        self.liczba_odpowiedzi = sum(len(p.get("odpowiedzi", [])) for p in do_bazy)
        self.liczba_zestawow = len(dane["zestawy"])

    def test_import_danych_startowych_i_eksport_okrezny(self):
        call_command("import_baza", stdout=io.StringIO())
        self.assertEqual(Zestaw.objects.count(), self.liczba_zestawow)
        self.assertEqual(Pytanie.objects.filter(status=GOTOWE).count(), self.liczba_gotowych)
        self.assertGreaterEqual(Pytanie.objects.filter(status=ANKIETA).count(), 5)
        self.assertEqual(Odpowiedz.objects.count(), self.liczba_odpowiedzi)
        self.assertTrue((self.eksport / "baza.json").exists())

        przed = punkty(Pytanie.objects.get(etykieta="Miasto"))
        self.assertGreater(przed["Kurów"], przed["Lubartów"])

        plik = self.eksport / "kopia.json"
        uslugi.zapisz_snapshot(force=True, sciezka=plik)
        Zestaw.objects.all().delete()
        Pytanie.objects.all().delete()
        self.assertEqual(Odpowiedz.objects.count(), 0)
        call_command("import_baza", str(plik), stdout=io.StringIO())
        self.assertEqual(Odpowiedz.objects.count(), self.liczba_odpowiedzi)
        self.assertEqual(punkty(Pytanie.objects.get(etykieta="Miasto")), przed)

    def test_import_jest_idempotentny(self):
        call_command("import_baza", stdout=io.StringIO())
        call_command("import_baza", stdout=io.StringIO())
        self.assertEqual(Odpowiedz.objects.count(), self.liczba_odpowiedzi)
        self.assertEqual(Pytanie.objects.count(), self.liczba_pytan)

    def test_import_przemianowuje_zamiast_kopiowac(self):
        """Stara wersja danych (zestaw, pytanie i odpowiedź pod dawnymi nazwami) przechodzi w nową
        razem ze zgłoszeniami graczy."""
        z = Zestaw.objects.create(nazwa="Stary zestaw")
        p = pytanie("Stara treść", odp=[("Stara nazwa", 10), ("Bez zmian", 5)], zestaw=z)
        uslugi.zapisz_zgloszenie(p, "Stara nazwa", "gra", "s1", odpowiedz=p.odpowiedzi.get(nazwa="Stara nazwa"))
        uslugi.importuj({
            "zestawy": [{"nazwa": "Nowy zestaw", "dawniej": "Stary zestaw"}],
            "pytania": [{
                "etykieta": "Miasto", "tresc": "Nowa treść", "dawniej": "Stara treść", "status": "gotowe",
                "zestawy": ["Nowy zestaw"],
                "odpowiedzi": [
                    {"nazwa": "Nowa nazwa", "dawniej": "Stara nazwa", "aliasy": ["Stara nazwa"], "waga_startowa": 10},
                    {"nazwa": "Bez zmian", "waga_startowa": 5},
                ],
            }],
        })
        self.assertEqual(Zestaw.objects.get().nazwa, "Nowy zestaw")
        p = Pytanie.objects.get()
        self.assertEqual(p.tresc, "Nowa treść")
        self.assertEqual(list(p.zestawy.values_list("nazwa", flat=True)), ["Nowy zestaw"])
        self.assertEqual(sorted(p.odpowiedzi.values_list("nazwa", flat=True)), ["Bez zmian", "Nowa nazwa"])
        self.assertEqual(Zgloszenie.objects.get().odpowiedz.nazwa, "Nowa nazwa")

    def test_import_usuwa_wskazane_duplikaty_i_dopasowuje_ich_zgloszenia(self):
        p = pytanie(odp=[("Muzeum Narodowe", 10), ("Muzeum Lubelskie", 5)])
        uslugi.zapisz_zgloszenie(p, "Muzeum Lubelskie", "gra", "s1", odpowiedz=p.odpowiedzi.get(nazwa="Muzeum Lubelskie"))
        uslugi.importuj({"pytania": [{
            "etykieta": "Miasto", "tresc": p.tresc, "status": "gotowe", "usun": ["Muzeum Lubelskie"],
            "odpowiedzi": [{"nazwa": "Muzeum Narodowe", "aliasy": ["Muzeum Lubelskie"], "waga_startowa": 10}],
        }]})
        self.assertEqual(list(p.odpowiedzi.values_list("nazwa", flat=True)), ["Muzeum Narodowe"])
        self.assertEqual(Zgloszenie.objects.get().odpowiedz.nazwa, "Muzeum Narodowe")

    def test_wycofane_pytania_tylko_archiwizujemy(self):
        wycofane = {"etykieta": "Osoba", "tresc": "Podaj osobę.", "status": "archiwum", "tylko_istniejace": True}
        uslugi.importuj({"pytania": [wycofane]})
        self.assertFalse(Pytanie.objects.exists())  # w nowej bazie go nie ma
        pytanie("Podaj osobę.", etykieta="Osoba")
        uslugi.importuj({"pytania": [wycofane]})
        self.assertEqual(Pytanie.objects.get().status, Pytanie.Status.ARCHIWUM)

    def test_import_odrzuca_zle_dane(self):
        with self.assertRaises(ValueError):
            uslugi.importuj({"nie": "to"})
        with self.assertRaises(ValueError):
            uslugi.importuj({"pytania": [{"etykieta": "A", "tresc": "B", "status": "zly"}]})

    def test_zgloszenia_z_ankiety_przezywaja_ponowny_import(self):
        call_command("import_baza", stdout=io.StringIO())
        p = Pytanie.objects.get(etykieta="Miasto")
        uslugi.zapisz_zgloszenie(p, "Kurów", "ankieta", "s1", odpowiedz=dopasuj("Kurów", p.odpowiedzi.all()))
        call_command("import_baza", stdout=io.StringIO())
        self.assertEqual(Zgloszenie.objects.get().odpowiedz.nazwa, "Kurów")

    def test_komenda_eksportu_zapisuje_pliki(self):
        call_command("import_baza", stdout=io.StringIO())
        katalog = self.eksport / "out"
        call_command("export_baza", katalog=str(katalog), stdout=io.StringIO())
        self.assertTrue((katalog / "baza.json").exists())
        self.assertTrue((katalog / "zgloszenia.csv").exists())

    def test_komenda_przelicz(self):
        call_command("import_baza", stdout=io.StringIO())
        out = io.StringIO()
        call_command("przelicz", stdout=out)
        self.assertIn(f"Przeliczono pytań: {self.liczba_pytan}", out.getvalue())

    def test_plik_startowy_istnieje(self):
        self.assertTrue(DOMYSLNY_PLIK.exists())


class JakoscDanychTests(TestCase):
    """Sprawdza plik z danymi startowymi bez bazy: każde pytanie ma zamkniętą listę odpowiedzi,
    a każdy zapis prowadzi do dokładnie jednej odpowiedzi."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dane = dane_startowe()
        cls.gotowe = [p for p in cls.dane["pytania"] if p["status"] == "gotowe"]

    def test_zestawy_maja_pelna_gre(self):
        for z in self.dane["zestawy"]:
            w_zestawie = [p for p in self.gotowe if z["nazwa"] in p["zestawy"]]
            self.assertGreaterEqual(len(w_zestawie), 7, z["nazwa"])

    def test_pytania_maja_zrodlo_i_odpowiedzi(self):
        for p in self.gotowe:
            self.assertTrue(p.get("zrodlo"), p["etykieta"])
            self.assertGreaterEqual(len(p["odpowiedzi"]), 7, p["etykieta"])
            self.assertTrue(all(o["waga_startowa"] >= 1 for o in p["odpowiedzi"]), p["etykieta"])

    def test_kazdy_zapis_prowadzi_do_jednej_odpowiedzi(self):
        class O:
            def __init__(self, d):
                self.nazwa, self.aliasy = d["nazwa"], d["aliasy"]

            def nazwy(self):
                return [self.nazwa, *self.aliasy]

        for p in self.gotowe:
            odpowiedzi = [O(o) for o in p["odpowiedzi"]]
            widziane = {}
            for o in odpowiedzi:
                for zapis in o.nazwy():
                    n = normalizuj(zapis)
                    self.assertEqual(widziane.setdefault(n, o.nazwa), o.nazwa, f"{p['etykieta']}: „{zapis}”")
                    # Gracz, który wpisze dokładnie nazwę albo alias, trafia w tę odpowiedź.
                    self.assertIs(dopasuj(zapis, odpowiedzi), o, f"{p['etykieta']}: „{zapis}”")

    def test_miasta_zgodne_z_gus(self):
        miasta = next(p for p in self.gotowe if p["etykieta"] == "Miasto")
        nazwy = {o["nazwa"] for o in miasta["odpowiedzi"]}
        self.assertEqual(len(nazwy), 58)  # stan na 1 stycznia 2026 r.
        self.assertIn("Janów Podlaski", nazwy)  # prawa miejskie od 2026 r.
        male = next(p for p in self.gotowe if p["etykieta"] == "Małe miasto")
        self.assertTrue({o["nazwa"] for o in male["odpowiedzi"]} < nazwy)
        self.assertNotIn("Lublin", {o["nazwa"] for o in male["odpowiedzi"]})
