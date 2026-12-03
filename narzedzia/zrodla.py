"""Pobieranie danych źródłowych do budowy bazy odpowiedzi.

* GUS, Bank Danych Lokalnych (bdl.stat.gov.pl): liczba ludności, zbiory, skład gatunkowy lasów.
* Wikimedia (wikimedia.org): roczna liczba wyświetleń artykułów polskiej Wikipedii, czyli
  miara tego, jak znana jest dana odpowiedź.
* Polska Wikipedia (pl.wikipedia.org): surowy tekst artykułów.

Każda odpowiedź serwera trafia do narzedzia/.cache, więc ponowne uruchomienie nie obciąża
serwisów i daje ten sam wynik. Żeby pobrać świeże dane, usuń ten katalog.
"""
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent / ".cache"
UA = "LubelskaNisza/1.0 (quiz o Lubelszczyznie; budowa bazy odpowiedzi)"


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
                time.sleep(int(czekaj) + 1 if czekaj.isdigit() else 5 * (proba + 1))
                continue
            raise
        plik.write_text(tekst, encoding="utf-8")
        time.sleep(pauza)
        return tekst
    raise RuntimeError(f"Serwer wciąż odmawia: {url}")


def wiki(tytul):
    """Surowy tekst (wikikod) artykułu polskiej Wikipedii albo None, gdy go nie ma."""
    url = "https://pl.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": tytul, "action": "raw"})
    try:
        return _pobierz(url)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def odslony(tytul, od="20250101", do="20251231"):
    """Liczba wyświetleń artykułu przez ludzi (bez botów) w podanym okresie."""
    t = urllib.parse.quote(tytul.replace(" ", "_"), safe="")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"pl.wikipedia/all-access/user/{t}/monthly/{od}00/{do}00"
    )
    try:
        dane = json.loads(_pobierz(url))
    except urllib.error.HTTPError as e:
        if e.code == 404:  # brak artykułu albo zero wyświetleń
            return 0
        raise
    return sum(m["views"] for m in dane["items"])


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
