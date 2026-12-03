"""Buduje gra/dane/baza_startowa.json z definicji (narzedzia/pytania.py) i danych źródłowych.

    python narzedzia/buduj_baze.py            # zapisuje plik i wypisuje krótki raport
    python narzedzia/buduj_baze.py --raport   # dodatkowo pełna lista odpowiedzi z wagami i punktami

Skąd biorą się wagi startowe (szacunkowa popularność odpowiedzi, zanim zagrają pierwsi gracze):
1. Dla każdej odpowiedzi liczymy wskaźnik znajomości: liczbę wyświetleń jej artykułu w polskiej
   Wikipedii w ostatnich 60 dniach (po przekierowaniach; tyle daje API Wikipedii przy pytaniu hurtem),
   z przyciętymi jednodniowymi skokami (zob. zrodla.bez_skokow).
   W pytaniach "mieszanych" to średnia geometryczna wyświetleń i liczby ze statystyki
   (mieszkańcy, udział w zbiorach albo w lasach, liczba studentów; wszystko według GUS).
2. Najbardziej znana odpowiedź dostaje wagę 500, pozostałe proporcjonalnie do wskaźnika
   podniesionego do potęgi gamma. Gamma (od 1 do 3) jest dobrana dla każdego pytania tak, żeby
   najmniej znana jedna czwarta odpowiedzi była warta pełne 100 punktów. Potęga większa od 1
   oddaje to, że w quizie najczęstsze odpowiedzi skupiają się bardziej niż ruch w Wikipedii.
   W krótkich listach odpowiedzi znanych podobnie (np. powiaty) nawet gamma 3 nie wystarcza
   i najrzadsze odpowiedzi startują poniżej 100 punktów, co odpowiada rzeczywistości.
Te wagi to tylko start: potem popularność liczy się z ankiety i z odpowiedzi graczy.
"""
import json
import math
import re
import sys
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
KORZEN = KATALOG.parent
sys.path.insert(0, str(KATALOG))
sys.path.insert(0, str(KORZEN))

import pytania as P  # noqa: E402
import zrodla as Z  # noqa: E402
from gra.tekst import normalizuj  # noqa: E402

WYJSCIE = KORZEN / "gra" / "dane" / "baza_startowa.json"
WOJEWODZTWO = "060600000000"  # województwo lubelskie w BDL
ROK_GUS = 2025
LUDNOSC = 72305  # BDL: ludność ogółem (stan na 31 XII)
WAGA_MAX = 500
SKALA = 300  # ta sama co SKALA_RZADKOSCI w ustawieniach gry
KWANTYL_PERELEK = 0.25
GAMMA_MAX = 3.0


def bez_nawiasu(tytul):
    return re.sub(r"\s*\([^)]*\)\s*$", "", tytul).strip()


def tytuly(wiki):
    """Tytuły artykułów odpowiedzi: None (brak artykułu), jeden tytuł albo krotka tytułów."""
    if not wiki:
        return ()
    return wiki if isinstance(wiki, tuple) else (wiki,)


# ---------------------------------------------------------------- pytania liczone z GUS
def _ludnosc(poziom):
    jednostki = Z.bdl_wszystko("units", **{"parent-id": WOJEWODZTWO, "level": poziom})
    dane = Z.bdl_wszystko(
        f"data/by-variable/{LUDNOSC}", **{"unit-parent-id": WOJEWODZTWO, "unit-level": poziom, "year": ROK_GUS}
    )
    return jednostki, {d["id"]: d["values"][0]["val"] for d in dane}


def miasta():
    """{nazwa miasta: liczba mieszkańców} według BDL (gminy miejskie i miasta w gminach miejsko-wiejskich)."""
    jednostki, ludnosc = _ludnosc(6)
    wynik = {}
    for j in jednostki:
        if j["kind"] not in ("1", "4"):
            continue
        nazwa = j["name"].replace(" - miasto", "").strip()
        liczba = ludnosc.get(j["id"]) or P.LUDNOSC_SPOZA_BDL.get(nazwa)
        # Ta sama nazwa może wystąpić dwa razy, gdy gmina zmieniła rodzaj (Stoczek Łukowski w 2026 r.).
        wynik[nazwa] = max(wynik.get(nazwa) or 0, liczba or 0) or None
    braki = [n for n, l in wynik.items() if not l]
    if braki:
        raise SystemExit(f"Brak liczby mieszkańców dla: {', '.join(braki)} (uzupełnij LUDNOSC_SPOZA_BDL)")
    return wynik


def odpowiedzi_miast(prog=None):
    lista = []
    for nazwa, ludnosc in sorted(miasta().items(), key=lambda kv: -kv[1]):
        if prog and ludnosc >= prog:
            continue
        lista.append(P.o(nazwa, P.WIKI_MIAST.get(nazwa, nazwa), *P.ALIASY_MIAST.get(nazwa, []), dane=ludnosc))
    return lista


def odpowiedzi_powiatow():
    jednostki, ludnosc = _ludnosc(5)
    lista = []
    for j in sorted(jednostki, key=lambda j: -ludnosc[j["id"]]):
        nazwa = j["name"]
        if nazwa.startswith("Powiat m. "):
            miasto = nazwa.removeprefix("Powiat m. ")
            # Artykuł o mieście czyta się z zupełnie innych powodów niż o powiecie, więc mocno go ścinamy:
            # gracz pytany o powiat dużo częściej poda "lubelski" niż "Lublin".
            lista.append(P.o(f"{miasto} (miasto na prawach powiatu)", miasto, miasto, f"Powiat grodzki {miasto}",
                             f"Powiat miejski {miasto}", x=0.02, dane=ludnosc[j["id"]]))
        else:
            przymiotnik = nazwa.removeprefix("Powiat ")
            lista.append(P.o(nazwa, P.WIKI_POWIATOW.get(nazwa), przymiotnik, dane=ludnosc[j["id"]]))
    return lista


def odpowiedzi_rzek():
    grupy = {}
    for tytul in P.RZEKI:
        grupy.setdefault(bez_nawiasu(tytul), []).append(tytul)
    return [P.o(n, tuple(t), *P.ALIASY_RZEK.get(n, [])) for n, t in grupy.items()]


def odpowiedzi_rezerwatow():
    grupy = {}
    for tytul in P.REZERWATY:
        nazwa = bez_nawiasu(tytul.removeprefix("Rezerwat przyrody "))
        nazwa = re.sub(r"„([^”]+)”.*", r"\1", nazwa)  # „Las Ochoża” imienia Marka Kellera -> Las Ochoża
        grupy.setdefault(nazwa, []).append(tytul)
    return [P.o(f"Rezerwat {n}", tuple(t), n) for n, t in grupy.items()]


GENERATORY = {
    "miasta": odpowiedzi_miast,
    "male_miasta": lambda: odpowiedzi_miast(prog=10_000),
    "powiaty": odpowiedzi_powiatow,
    "rzeki": odpowiedzi_rzek,
    "rezerwaty": odpowiedzi_rezerwatow,
}


# ---------------------------------------------------------------- wagi
def punkty(waga, maks):
    return max(5, min(100, round(100 * math.log(maks / waga) / math.log(SKALA))))


def policz_wagi(odpowiedzi, tryb, wysw):
    """Wagi startowe odpowiedzi jednego pytania. `wysw`: {tytuł: wyświetlenia albo None}."""
    for a in odpowiedzi:
        t = tytuly(a["wiki"])
        a["wysw"] = sum(wysw[x] or 0 for x in t)
        a["brak_artykulu"] = [x for x in t if wysw[x] is None]
    znane = [max(a["wysw"] * a["x"], 1.0) for a in odpowiedzi]
    if tryb == "mieszane":
        if any(a["dane"] is None for a in odpowiedzi):
            raise SystemExit("Pytanie z wagami mieszanymi wymaga `dane` przy każdej odpowiedzi")
        mz, md = max(znane), max(a["dane"] for a in odpowiedzi)
        wskaznik = [math.sqrt(z / mz * a["dane"] / md) for z, a in zip(znane, odpowiedzi)]
    else:
        wskaznik = [z / max(znane) for z in znane]

    malejaco = sorted(wskaznik, reverse=True)
    prog = malejaco[min(len(malejaco) - 1, int(len(malejaco) * (1 - KWANTYL_PERELEK)))]
    gamma = 1.0
    if 0 < prog < malejaco[0]:
        gamma = min(GAMMA_MAX, max(1.0, math.log(SKALA) / math.log(malejaco[0] / prog)))
    for a, w in zip(odpowiedzi, wskaznik):
        a["waga"] = max(1, round(WAGA_MAX * (w / malejaco[0]) ** gamma))
    return gamma


def sprawdz_kolizje(etykieta, odpowiedzi):
    """Każdy zapis (nazwa albo alias) może prowadzić tylko do jednej odpowiedzi w pytaniu."""
    widziane = {}
    for a in odpowiedzi:
        for n in {normalizuj(x) for x in [a["nazwa"], *a["aliasy"]]}:
            if n in widziane and widziane[n] != a["nazwa"]:
                raise SystemExit(f"{etykieta}: zapis „{n}” pasuje do „{widziane[n]}” i „{a['nazwa']}”")
            widziane[n] = a["nazwa"]


def aliasy_bez_powtorzen(a):
    """Aliasy różne od nazwy i od siebie po normalizacji."""
    byly = {normalizuj(a["nazwa"])}
    wynik = []
    for alias in a["aliasy"]:
        n = normalizuj(alias)
        if n and n not in byly:
            byly.add(n)
            wynik.append(alias)
    return wynik


# ---------------------------------------------------------------- budowa pliku
def buduj(raport=False):
    zestawy = [
        {k: v for k, v in z.items() if v is not None} | {"aktywny": True} for z in P.ZESTAWY
    ]
    listy = []
    for p in P.PYTANIA:
        odp = p["odpowiedzi"]
        if p["gus"]:
            odp = GENERATORY[p["gus"]]()
        elif isinstance(odp, str):
            odp = GENERATORY[odp]()
        odp = [dict(a) for a in odp]
        sprawdz_kolizje(p["etykieta"], odp)
        listy.append(odp)
    wysw, (od, do) = Z.wyswietlenia(t for odp in listy for a in odp for t in tytuly(a["wiki"]))
    print(f"Wyświetlenia artykułów: {od} – {do}\n")

    pytania = []
    for p, odp in zip(P.PYTANIA, listy):
        gamma = policz_wagi(odp, p["wagi"], wysw)
        odp.sort(key=lambda a: (-a["waga"], a["nazwa"]))
        maks = odp[0]["waga"]

        bez_artykulu = [a["nazwa"] for a in odp if a["brak_artykulu"]]
        print(f"{p['etykieta']:20s} odpowiedzi {len(odp):3d}  gamma {gamma:.2f}  "
              f"najczęstsze: {', '.join(a['nazwa'] for a in odp[:3])}")
        if bez_artykulu:
            print(f"{'':20s} bez artykułu w Wikipedii (albo tytuł prowadzi do ujednoznacznienia): "
                  f"{', '.join(bez_artykulu)}")
        if raport:
            for a in odp:
                print(f"    {a['waga']:4d}  {punkty(a['waga'], maks):3d} pkt  {a['wysw']:8d} wyśw.  {a['nazwa']}")

        wpis = {
            "etykieta": p["etykieta"],
            "tresc": p["tresc"],
            "status": p["status"],
            "zestawy": p["zestawy"],
            "zrodlo": p["zrodlo"],
        }
        if p["dawniej"]:
            wpis["dawniej"] = p["dawniej"]
        if p["usun"]:
            wpis["usun"] = p["usun"]
        wpis["odpowiedzi"] = []
        for a in odp:
            o = {"nazwa": a["nazwa"], "aliasy": aliasy_bez_powtorzen(a), "waga_startowa": a["waga"]}
            if a["dawniej"]:
                o["dawniej"] = a["dawniej"]
            wpis["odpowiedzi"].append(o)
        pytania.append(wpis)

    for etykieta, tresc in P.ANKIETA:
        pytania.append({"etykieta": etykieta, "tresc": tresc, "status": "ankieta", "zestawy": []})
    for etykieta, tresc in P.WYCOFANE:
        pytania.append({
            "etykieta": etykieta, "tresc": tresc, "status": "archiwum", "zestawy": [], "tylko_istniejace": True,
        })

    dane = {
        "wersja": 2,
        "opis": "Dane startowe: zestawy, pytania i odpowiedzi z wagami zbudowanymi z danych GUS "
                "i Wikipedii (narzedzia/buduj_baze.py), pytania do ankiety oraz wycofane pytania do archiwum.",
        "zrodla": {
            "gus": f"GUS, Bank Danych Lokalnych (bdl.stat.gov.pl), dane za {ROK_GUS} r.",
            "wikipedia": "Polska Wikipedia: listy i kategorie, stan z grudnia 2026 r.",
            "wyswietlenia": f"API polskiej Wikipedii: wyświetlenia artykułów (bez botów) od {od} do {do}",
        },
        "zestawy": zestawy,
        "pytania": pytania,
    }
    WYJSCIE.write_text(json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    gotowe = [p for p in pytania if p["status"] == "gotowe"]
    print(f"\nZapisano {WYJSCIE.relative_to(KORZEN)}: {len(gotowe)} pytań do gry, "
          f"{sum(len(p['odpowiedzi']) for p in gotowe)} odpowiedzi.")


if __name__ == "__main__":
    buduj(raport="--raport" in sys.argv)
