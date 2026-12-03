"""Pobieranie danych źródłowych do budowy bazy odpowiedzi.

* GUS, Bank Danych Lokalnych (bdl.stat.gov.pl): liczba ludności, zbiory, skład gatunkowy lasów.
* API polskiej Wikipedii (pl.wikipedia.org): liczba wyświetleń artykułów w ostatnich 60 dniach,
  czyli miara tego, jak znana jest dana odpowiedź. Pytamy hurtem, po 50 tytułów naraz:
  pojedyncze zapytania o wyświetlenia serwis szybko ogranicza.

Każda odpowiedź serwera trafia do narzedzia/.cache, więc ponowne uruchomienie nie obciąża
serwisów i daje ten sam wynik. Żeby pobrać świeże dane, usuń ten katalog.
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent / ".cache"
UA = "LubelskaNisza/1.0 (quiz o Lubelszczyznie; budowa bazy odpowiedzi)"
pobrane = 0  # ile odpowiedzi przyszło z sieci (nie z cache) w tym uruchomieniu


def komunikat(tekst):
    """Bieżący postęp na stderr (raport idzie na stdout)."""
    print(tekst, file=sys.stderr, flush=True)


def _pobierz(url, pauza=1.0):
    CACHE.mkdir(exist_ok=True)
    plik = CACHE / hashlib.sha1(url.encode()).hexdigest()
    if plik.exists():
        return plik.read_text(encoding="utf-8")
    for proba in range(12):
        zadanie = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(zadanie, timeout=60) as r:
                tekst = r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503):
                # Serwisy Wikimedia ograniczają liczbę zapytań i mówią, ile odczekać: słuchamy ich.
                czekaj = e.headers.get("Retry-After", "")
                sekundy = int(czekaj) + 1 if czekaj.isdigit() else 5 * (proba + 1)
                komunikat(f"    {urllib.parse.urlsplit(url).hostname} prosi o przerwę: czekam {sekundy} s")
                time.sleep(sekundy)
                continue
            raise
        plik.write_text(tekst, encoding="utf-8")
        global pobrane
        pobrane += 1
        time.sleep(pauza)
        return tekst
    raise RuntimeError(f"Serwer wciąż odmawia: {url}")


API_WIKIPEDII = "https://pl.wikipedia.org/w/api.php?"
PARTIA = 50  # tyle tytułów API przyjmuje w jednym zapytaniu


def wyswietlenia(tytuly, dni=60):
    """Wyświetlenia artykułów przez ludzi w ostatnich `dni` dniach: ({tytuł: liczba albo None}, (od, do)).
    Przekierowania prowadzą do artykułu docelowego. None oznacza, że artykułu nie ma albo że to
    strona ujednoznaczniająca (jej wyświetlenia nic nie mówią: trzeba podać właściwy tytuł)."""
    wynik, daty = {}, set()
    tytuly = sorted(set(tytuly))
    for i in range(0, len(tytuly), PARTIA):
        partia = tytuly[i:i + PARTIA]
        komunikat(f"  wyświetlenia: {i + len(partia)}/{len(tytuly)} artykułów")
        parametry = {
            "action": "query", "format": "json", "formatversion": "2", "redirects": "1",
            "prop": "pageviews|pageprops", "ppprop": "disambiguation", "pvipdays": str(dni),
            "titles": "|".join(partia),
        }
        strony, cel, dalej = {}, {}, {}
        while True:
            odp = json.loads(_pobierz(API_WIKIPEDII + urllib.parse.urlencode(parametry | dalej)))
            q = odp.get("query", {})
            for zmiana in q.get("normalized", []) + q.get("redirects", []):
                cel[zmiana["from"]] = zmiana["to"]
            for strona in q.get("pages", []):
                brak = strona.get("missing") or strona.get("invalid") or "disambiguation" in strona.get("pageprops", {})
                wpis = strony.setdefault(strona["title"], {"brak": bool(brak), "liczba": 0})
                if "pageviews" in strona:  # przy kontynuacji dane strony przychodzą w jednej z odpowiedzi
                    wpis["liczba"] = sum(v or 0 for v in strona["pageviews"].values())
                    daty.update(strona["pageviews"])
            if "continue" not in odp:
                break
            dalej = odp["continue"]
        for t in partia:
            docelowy = t
            for _ in range(3):  # normalizacja, potem przekierowanie
                docelowy = cel.get(docelowy, docelowy)
            strona = strony.get(docelowy)
            wynik[t] = None if strona is None or strona["brak"] else strona["liczba"]
    return wynik, (min(daty), max(daty)) if daty else (None, None)


def bdl(sciezka, **parametry):
    parametry.setdefault("format", "json")
    parametry.setdefault("page-size", 100)
    url = f"https://bdl.stat.gov.pl/api/v1/{sciezka}?" + urllib.parse.urlencode(parametry)
    return json.loads(_pobierz(url, pauza=0.5))


def bdl_wszystko(sciezka, **parametry):
    """Wszystkie strony wyniku zapytania do BDL."""
    wynik, strona = [], 0
    while True:
        r = bdl(sciezka, page=strona, **parametry)
        wynik += r["results"]
        if "next" not in r.get("links", {}):
            return wynik
        strona += 1


def bdl_wartosc(zmienna, jednostka, rok):
    """Wartość zmiennej BDL dla jednostki w danym roku (albo None)."""
    r = bdl(f"data/by-unit/{jednostka}", **{"var-id": zmienna, "year": rok})
    if not r.get("results"):
        return None
    wartosci = r["results"][0]["values"]
    return wartosci[0]["val"] if wartosci else None
