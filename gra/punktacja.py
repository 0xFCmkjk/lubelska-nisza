"""Obliczanie popularności odpowiedzi i punktów.

Popularność odpowiedzi to połączenie dwóch źródeł:
  * danych startowych (`Odpowiedz.waga_startowa`), traktowanych jak SILA_DANYCH_STARTOWYCH
    wirtualnych ankietowanych rozdzielonych proporcjonalnie do wag,
  * prawdziwych zgłoszeń z ankiety.
Dzięki temu nowe pytanie działa od razu, a w miarę zbierania odpowiedzi dane startowe
przestają mieć znaczenie.

Punkty zależą od tego, ile razy dana odpowiedź jest rzadsza od najpopularniejszej:
skala logarytmiczna, 100 pkt dla odpowiedzi co najmniej SKALA_RZADKOSCI razy rzadszej.
"""
import math
from dataclasses import dataclass

from django.conf import settings
from django.db.models import Count, Q

from .models import Odpowiedz


@dataclass
class Wynik:
    odpowiedz: Odpowiedz
    liczba: int  # zgłoszenia liczone do popularności
    udzial: float  # 0..1, wśród zatwierdzonych odpowiedzi
    punkty: int


def punkty_z_proporcji(r):
    """`r` to udział odpowiedzi podzielony przez udział najpopularniejszej (0..1)."""
    if r <= 0:
        return 100
    p = 100 * math.log(1 / r) / math.log(settings.SKALA_RZADKOSCI)
    return max(settings.MIN_PUNKTOW, min(100, round(p)))


def licz_popularnosc(pytanie):
    """Lista `Wynik` posortowana od najpopularniejszej odpowiedzi."""
    odpowiedzi = list(
        pytanie.odpowiedzi.annotate(
            n=Count("zgloszenia", filter=Q(zgloszenia__zrodlo__in=settings.POPULARNOSC_ZRODLA))
        )
    )
    if not odpowiedzi:
        return []

    suma_wag = sum(o.waga_startowa for o in odpowiedzi)
    sila = settings.SILA_DANYCH_STARTOWYCH
    wagi = [(sila * o.waga_startowa / suma_wag if suma_wag else 0) + o.n for o in odpowiedzi]
    razem = sum(wagi)

    if razem == 0:  # nie mamy żadnych danych, więc wszystkie odpowiedzi są równie "rzadkie"
        wyniki = [Wynik(o, o.n, 0.0, 50) for o in odpowiedzi]
    else:
        udzialy = [w / razem for w in wagi]
        maks = max(udzialy)
        wyniki = [Wynik(o, o.n, u, punkty_z_proporcji(u / maks)) for o, u in zip(odpowiedzi, udzialy)]
    return sorted(wyniki, key=lambda w: (-w.udzial, w.odpowiedz.nazwa))


def ocena(punkty):
    """Opisowa ocena rzadkości odpowiedzi pokazywana graczowi."""
    if punkty >= 85:
        return "Prawdziwa perełka"
    if punkty >= 60:
        return "Rzadka odpowiedź"
    if punkty >= 35:
        return "Mniej oczywista"
    if punkty >= 15:
        return "Dość popularna"
    return "Oczywisty wybór"
