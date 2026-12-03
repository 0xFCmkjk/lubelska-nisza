"""Operacje na danych: zapis zgłoszeń, przeliczanie, eksport do pliku i import."""
import csv
import hashlib
import io
import json
import os
import time
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Odpowiedz, Pytanie, Zestaw, Zgloszenie
from .punktacja import licz_popularnosc
from .tekst import dopasuj, normalizuj

WERSJA_FORMATU = 1


# ---------------------------------------------------------------- zgłoszenia
def zapisz_zgloszenie(pytanie, tekst, zrodlo, sesja, odpowiedz=None):
    """Zapisuje odpowiedź uczestnika. Zwraca zgłoszenie albo None, gdy tekst jest pusty
    lub ta sesja odpowiedziała już w ankiecie na to pytanie."""
    tekst = " ".join(str(tekst).split())[: settings.MAX_DLUGOSC_ODPOWIEDZI]
    norm = normalizuj(tekst)
    if not norm:
        return None
    try:
        with transaction.atomic():
            return Zgloszenie.objects.create(
                pytanie=pytanie, tekst=tekst, tekst_norm=norm, odpowiedz=odpowiedz, zrodlo=zrodlo, sesja=sesja
            )
    except IntegrityError:
        return None


def przypisz_zgloszenia(pytanie):
    """Ponownie dopasowuje wszystkie zgłoszenia pytania do aktualnej listy odpowiedzi."""
    odpowiedzi = list(pytanie.odpowiedzi.all())
    for norm in list(pytanie.zgloszenia.values_list("tekst_norm", flat=True).distinct()):
        # Normalizacja mogła się zmienić (np. nowe pomijane prefiksy), więc odświeżamy też tekst_norm.
        nowa = normalizuj(norm) or norm
        pytanie.zgloszenia.filter(tekst_norm=norm).update(tekst_norm=nowa, odpowiedz=dopasuj(nowa, odpowiedzi))


def przelicz_pytanie(pytanie, snapshot=True):
    """Dopasowuje zgłoszenia na nowo i (opcjonalnie) odświeża plik z całą bazą."""
    przypisz_zgloszenia(pytanie)
    if snapshot:
        zapisz_snapshot(force=True)


# ---------------------------------------------------------------- eksport
def buduj_snapshot():
    """Cała baza (zestawy, pytania, odpowiedzi z popularnością) jako słownik gotowy do JSON-a.
    Ten sam format przyjmuje `importuj`."""
    zestawy = [
        {"nazwa": z.nazwa, "opis": z.opis, "kolejnosc": z.kolejnosc, "aktywny": z.aktywny}
        for z in Zestaw.objects.all()
    ]
    pytania = []
    for p in Pytanie.objects.prefetch_related("zestawy"):
        wyniki = licz_popularnosc(p)
        pytania.append(
            {
                "etykieta": p.etykieta,
                "tresc": p.tresc,
                "status": p.status,
                "zestawy": [z.nazwa for z in p.zestawy.all()],
                "liczba_zgloszen": p.zgloszenia.filter(zrodlo=Zgloszenie.Zrodlo.ANKIETA).count(),
                "liczba_zgloszen_z_gry": p.zgloszenia.filter(zrodlo=Zgloszenie.Zrodlo.GRA).count(),
                "odpowiedzi": [
                    {
                        "nazwa": w.odpowiedz.nazwa,
                        "aliasy": w.odpowiedz.aliasy_lista(),
                        "waga_startowa": w.odpowiedz.waga_startowa,
                        "zgloszenia": w.liczba,
                        "z_ankiety": w.z_ankiety,
                        "z_gry": w.z_gry,
                        "udzial": round(w.udzial, 6),
                        "punkty": w.punkty,
                        "trend": w.trend,
                    }
                    for w in wyniki
                ],
            }
        )
    return {
        "wersja": WERSJA_FORMATU,
        "wygenerowano": timezone.now().isoformat(timespec="seconds"),
        "zestawy": zestawy,
        "pytania": pytania,
    }


def snapshot_json(dane=None):
    return json.dumps(dane or buduj_snapshot(), ensure_ascii=False, indent=2) + "\n"


def zapisz_snapshot(force=False, sciezka=None):
    """Zapisuje całą bazę do pliku JSON (atomowo). Bez `force` nie częściej niż co SNAPSHOT_CO_SEKUND."""
    sciezka = Path(sciezka) if sciezka else Path(settings.EKSPORT_DIR) / "baza.json"
    if not force and sciezka.exists() and time.time() - sciezka.stat().st_mtime < settings.SNAPSHOT_CO_SEKUND:
        return None
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    tmp = sciezka.with_name(sciezka.name + ".tmp")
    tmp.write_text(snapshot_json(), encoding="utf-8")
    os.replace(tmp, sciezka)
    return sciezka


def zgloszenia_csv():
    """Wszystkie zgłoszenia jako CSV (separator średnik i BOM, żeby polski Excel otworzył plik poprawnie)."""
    bufor = io.StringIO()
    w = csv.writer(bufor, delimiter=";")
    w.writerow(["data", "zrodlo", "pytanie", "wpisany_tekst", "dopasowana_odpowiedz", "uczestnik"])
    for z in Zgloszenie.objects.select_related("pytanie", "odpowiedz").order_by("id").iterator():
        uczestnik = hashlib.sha256(z.sesja.encode()).hexdigest()[:10] if z.sesja else ""
        w.writerow(
            [
                timezone.localtime(z.utworzono).strftime("%Y-%m-%d %H:%M:%S"),
                z.zrodlo,
                z.pytanie.tresc,
                z.tekst,
                z.odpowiedz.nazwa if z.odpowiedz else "",
                uczestnik,
            ]
        )
    return "﻿" + bufor.getvalue()


# ---------------------------------------------------------------- import
@transaction.atomic
def importuj(dane):
    """Wczytuje zestawy, pytania i odpowiedzi z formatu zapisanego przez `buduj_snapshot`.
    Istniejące rekordy są aktualizowane. Usuwamy tylko odpowiedzi wymienione w polu `usun` pytania.
    Pole `dawniej` (zestaw, pytanie, odpowiedź) zmienia nazwę istniejącego rekordu, zamiast tworzyć nowy,
    a pytania z `tylko_istniejace` są aktualizowane (np. archiwizowane), ale nie dodawane. Zwraca liczniki."""
    if not isinstance(dane, dict) or "pytania" not in dane:
        raise ValueError("Nieprawidłowy plik: brak listy pytań.")
    licznik = {"zestawy": 0, "pytania": 0, "odpowiedzi": 0}

    for z in dane.get("zestawy", []):
        _przemianuj(Zestaw.objects, "nazwa", z.get("dawniej"), z["nazwa"])
        Zestaw.objects.update_or_create(
            nazwa=z["nazwa"],
            defaults={
                "opis": z.get("opis", ""),
                "kolejnosc": int(z.get("kolejnosc", 0)),
                "aktywny": bool(z.get("aktywny", True)),
            },
        )
        licznik["zestawy"] += 1

    ruszone = []
    for p in dane["pytania"]:
        status = p.get("status", Pytanie.Status.ANKIETA)
        if status not in Pytanie.Status.values:
            raise ValueError(f"Nieznany status pytania: {status!r}")
        _przemianuj(Pytanie.objects, "tresc", p.get("dawniej"), p["tresc"])
        # Wycofane pytanie tylko archiwizujemy, jeśli już jest w bazie; do nowej bazy go nie dodajemy.
        if p.get("tylko_istniejace") and not Pytanie.objects.filter(tresc=p["tresc"]).exists():
            continue
        pytanie, _ = Pytanie.objects.update_or_create(
            tresc=p["tresc"], defaults={"etykieta": p["etykieta"], "status": status}
        )
        pytanie.zestawy.set([Zestaw.objects.get_or_create(nazwa=n)[0] for n in p.get("zestawy", [])])
        # Duplikaty i błędy z poprzednich wersji danych. Ich zgłoszenia tracą dopasowanie
        # i niżej są dopasowywane od nowa (zwykle do odpowiedzi, która przejęła ich alias).
        pytanie.odpowiedzi.filter(nazwa__in=p.get("usun", [])).delete()
        for o in p.get("odpowiedzi", []):
            _przemianuj(pytanie.odpowiedzi, "nazwa", o.get("dawniej"), o["nazwa"])
            Odpowiedz.objects.update_or_create(
                pytanie=pytanie,
                nazwa=o["nazwa"],
                defaults={
                    "aliasy": "\n".join(o.get("aliasy", [])),
                    "waga_startowa": int(o.get("waga_startowa", 0)),
                },
            )
            licznik["odpowiedzi"] += 1
        licznik["pytania"] += 1
        ruszone.append(pytanie)

    for pytanie in ruszone:
        przypisz_zgloszenia(pytanie)
    return licznik


def _przemianuj(rekordy, pole, dawniej, teraz):
    """Zmienia nazwę rekordu z `dawniej` na `teraz`, jeśli jest tylko stary. Dzięki temu nowa
    wersja danych zachowuje historię (zgłoszenia, przypisania do zestawów) zamiast tworzyć kopię."""
    if dawniej and dawniej != teraz and not rekordy.filter(**{pole: teraz}).exists():
        rekordy.filter(**{pole: dawniej}).update(**{pole: teraz})
