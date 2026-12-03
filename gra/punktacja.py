"""Obliczanie popularności odpowiedzi i punktów.

Popularność odpowiedzi to połączenie trzech źródeł:
  * danych startowych (`Odpowiedz.waga_startowa`), traktowanych jak SILA_DANYCH_STARTOWYCH
    wirtualnych ankietowanych rozdzielonych proporcjonalnie do wag,
  * zgłoszeń z ankiety (każdy ankietowany liczy się raz),
  * odpowiedzi graczy: każdy gracz liczy się raz dziennie na daną odpowiedź, z wagą WAGA_GRY,
    a jego głos z czasem słabnie (po POLTRWANIE_GRY_DNI dniach waży o połowę mniej).

Dzięki temu nowe pytanie działa od razu, a punktacja zmienia się w trakcie gry: odpowiedź,
na którą zaczyna wpadać wielu graczy, traci punkty, a ta, o której gracze zapominają,
z czasem znów zyskuje.

Punkty zależą od tego, ile razy dana odpowiedź jest rzadsza od najpopularniejszej:
skala logarytmiczna, 100 pkt dla odpowiedzi co najmniej SKALA_RZADKOSCI razy rzadszej.
"""
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from .models import Odpowiedz, Zgloszenie

ANKIETA = Zgloszenie.Zrodlo.ANKIETA
GRA = Zgloszenie.Zrodlo.GRA


@dataclass
class Wynik:
    odpowiedz: Odpowiedz
    z_ankiety: int  # ankietowani, którzy podali tę odpowiedź
    z_gry: int  # gracze, którzy ją podali (każdy liczony raz dziennie), bez wygaszania
    z_gry_ostatnio: int  # jak wyżej, ale tylko z ostatnich TREND_DNI dni
    udzial: float  # 0..1, wśród zatwierdzonych odpowiedzi
    punkty: int
    punkty_wczesniej: int  # ile punktów dawała TREND_DNI dni temu

    @property
    def liczba(self):
        """Wszystkie zgłoszenia, które wpływają na popularność (bez wag)."""
        return self.z_ankiety + self.z_gry

    @property
    def trend(self):
        """Zmiana punktów względem stanu sprzed TREND_DNI dni (ujemna: odpowiedź staje się popularna)."""
        return self.punkty - self.punkty_wczesniej


def punkty_z_proporcji(r):
    """`r` to udział odpowiedzi podzielony przez udział najpopularniejszej (0..1)."""
    if r <= 0:
        return 100
    p = 100 * math.log(1 / r) / math.log(settings.SKALA_RZADKOSCI)
    return max(settings.MIN_PUNKTOW, min(100, round(p)))


def waga_gracza(wiek_dni):
    """Ile wart jest jeden gracz, który podał odpowiedź `wiek_dni` dni temu."""
    poltrwanie = settings.POLTRWANIE_GRY_DNI
    zanik = 0.5 ** (wiek_dni / poltrwanie) if poltrwanie else 1.0
    return settings.WAGA_GRY * zanik


def _zliczenia(pytanie):
    """Zgłoszenia dopasowane do odpowiedzi, zsumowane po dniach:
    {odpowiedz_id: [(zrodlo, dzien, liczba)]}. Z gry liczymy osoby (sesje), nie wpisy,
    więc gracz, który gra kilka razy dziennie, nie podbija popularności swojej odpowiedzi."""
    wiersze = (
        Zgloszenie.objects.filter(pytanie=pytanie, odpowiedz__isnull=False)
        .annotate(dzien=TruncDate("utworzono"))
        .values("odpowiedz_id", "zrodlo", "dzien")
        .annotate(wpisy=Count("id"), osoby=Count("sesja", distinct=True))
        .order_by()
    )
    wynik = defaultdict(list)
    for w in wiersze:
        liczba = w["osoby"] if w["zrodlo"] == GRA else w["wpisy"]
        wynik[w["odpowiedz_id"]].append((w["zrodlo"], w["dzien"], liczba))
    return wynik


def _wagi(odpowiedzi, zliczenia, dzien):
    """Popularność każdej odpowiedzi według stanu na koniec dnia `dzien`."""
    suma_wag = sum(o.waga_startowa for o in odpowiedzi)
    sila = settings.SILA_DANYCH_STARTOWYCH
    wagi = []
    for o in odpowiedzi:
        w = sila * o.waga_startowa / suma_wag if suma_wag else 0.0
        for zrodlo, d, liczba in zliczenia.get(o.pk, ()):
            if d > dzien:
                continue
            if zrodlo == ANKIETA:
                w += liczba
            elif zrodlo == GRA:
                w += liczba * waga_gracza((dzien - d).days)
        wagi.append(w)
    return wagi


def _punkty(wagi):
    """(udziały, punkty) dla listy popularności."""
    razem = sum(wagi)
    if razem <= 0:  # nie mamy żadnych danych, więc wszystkie odpowiedzi są równie "rzadkie"
        return [0.0] * len(wagi), [50] * len(wagi)
    udzialy = [w / razem for w in wagi]
    maks = max(udzialy)
    return udzialy, [punkty_z_proporcji(u / maks) for u in udzialy]


def licz_popularnosc(pytanie, dzien=None):
    """Lista `Wynik` posortowana od najpopularniejszej odpowiedzi.

    `dzien` (domyślnie dzisiaj) pozwala policzyć punktację według stanu na wybrany dzień.
    """
    odpowiedzi = list(pytanie.odpowiedzi.all())
    if not odpowiedzi:
        return []
    dzien = dzien or timezone.localdate()
    wczesniej = dzien - timedelta(days=settings.TREND_DNI)
    zliczenia = _zliczenia(pytanie)

    udzialy, punkty = _punkty(_wagi(odpowiedzi, zliczenia, dzien))
    _, punkty_wczesniej = _punkty(_wagi(odpowiedzi, zliczenia, wczesniej))

    wyniki = []
    for o, u, p, pw in zip(odpowiedzi, udzialy, punkty, punkty_wczesniej):
        z = zliczenia.get(o.pk, ())
        wyniki.append(
            Wynik(
                odpowiedz=o,
                z_ankiety=sum(n for zr, d, n in z if zr == ANKIETA and d <= dzien),
                z_gry=sum(n for zr, d, n in z if zr == GRA and d <= dzien),
                z_gry_ostatnio=sum(n for zr, d, n in z if zr == GRA and wczesniej < d <= dzien),
                udzial=u,
                punkty=p,
                punkty_wczesniej=pw,
            )
        )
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
