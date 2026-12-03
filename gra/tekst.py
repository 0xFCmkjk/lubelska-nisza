"""Normalizacja tekstu i dopasowanie odpowiedzi gracza do bazy.

Ta sama logika działała wcześniej w JavaScripcie, więc wyniki są zgodne z prototypem.
"""
import re
import unicodedata

# Słowa, które gracze często dopisują na początku ("miasto Kurów", "rezerwat Szum") i które pomijamy.
# Dłuższe warianty muszą stać przed krótszymi ("rezerwat przyrody" przed "rezerwat").
PREFIKSY = (
    "miasto", "rzeka", "zwierze", "zabytek", "powiat", "jezioro", "zalew",
    "rezerwat przyrody", "rezerwat", "dzielnica", "osiedle",
)
_PREFIKS = re.compile(r"^(?:%s) " % "|".join(PREFIKSY))
_NIE_ALFANUM = re.compile(r"[^a-z0-9]+")


def normalizuj(tekst):
    """Małe litery, bez polskich znaków i znaków specjalnych, bez prefiksów typu "miasto".
    Prefiksy zdejmujemy po kolei ("rezerwat jezioro Moszne" -> "moszne"), ale nigdy do pustego tekstu."""
    s = unicodedata.normalize("NFD", str(tekst).lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("ł", "l")
    s = _NIE_ALFANUM.sub(" ", s).strip()
    while True:
        krotszy = _PREFIKS.sub("", s, count=1)
        if krotszy == s or not krotszy:
            return s
        s = krotszy


def odleglosc(a, b):
    """Odległość Levenshteina."""
    poprzedni = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        biezacy = [i]
        for j, cb in enumerate(b, 1):
            biezacy.append(min(poprzedni[j] + 1, biezacy[j - 1] + 1, poprzedni[j - 1] + (ca != cb)))
        poprzedni = biezacy
    return poprzedni[-1]


def tolerancja(dlugosc):
    """Ile literówek tolerujemy: krótkie nazwy muszą pasować dokładnie."""
    if dlugosc >= 11:
        return 2
    if dlugosc >= 7:
        return 1
    return 0


def dopasuj(tekst, odpowiedzi):
    """Zwraca najlepiej pasującą odpowiedź z podanej listy albo None.

    `odpowiedzi` to obiekty z metodą `nazwy()` (nazwa główna i aliasy).
    """
    x = normalizuj(tekst)
    if not x:
        return None
    najlepsza, najmniejsza = None, 99
    for odp in odpowiedzi:
        for nazwa in odp.nazwy():
            y = normalizuj(nazwa)
            if not y or abs(len(x) - len(y)) > 2:
                continue
            d = odleglosc(x, y)
            if d <= tolerancja(len(y)) and d < najmniejsza:
                najlepsza, najmniejsza = odp, d
    return najlepsza
