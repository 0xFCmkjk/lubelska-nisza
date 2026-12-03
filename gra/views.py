import json
import random
from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Max, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from . import uslugi
from .models import Odpowiedz, Pytanie, Zestaw, Zgloszenie
from .punktacja import licz_popularnosc, ocena
from .tekst import dopasuj, normalizuj

Z = Zgloszenie.Zrodlo


def klucz_sesji(request):
    """Anonimowy uczestnik jest rozpoznawany po sesji; tworzymy ją, gdy jeszcze nie istnieje."""
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def pytania_do_gry(zestaw):
    """Pytania zestawu, które mają status "gotowe" i dość zatwierdzonych odpowiedzi."""
    return (
        zestaw.pytania.filter(status=Pytanie.Status.GOTOWE)
        .annotate(liczba_odp=Count("odpowiedzi"))
        .filter(liczba_odp__gte=settings.MIN_ODPOWIEDZI_W_PYTANIU)
    )


# ---------------------------------------------------------------- gra
@ensure_csrf_cookie
def start(request):
    zestawy = []
    for z in Zestaw.objects.filter(aktywny=True):
        z.liczba_gotowych = pytania_do_gry(z).count()
        if z.liczba_gotowych >= settings.MIN_PYTAN_W_ZESTAWIE:
            zestawy.append(z)
    od = timezone.now() - timedelta(days=settings.TREND_DNI)
    return render(
        request,
        "gra/start.html",
        {
            "zestawy": zestawy,
            "liczba_pytan": settings.LICZBA_PYTAN_W_GRZE,
            "trend_dni": settings.TREND_DNI,
            "odpowiedzi_graczy": Zgloszenie.objects.filter(zrodlo=Z.GRA, utworzono__gte=od).count(),
        },
    )


@require_GET
def api_zestaw(request, pk):
    """Losuje pytania z zestawu. Odpowiedzi nie opuszczają serwera."""
    zestaw = get_object_or_404(Zestaw, pk=pk, aktywny=True)
    pytania = list(pytania_do_gry(zestaw))
    if len(pytania) < settings.MIN_PYTAN_W_ZESTAWIE:
        return JsonResponse({"blad": "Zestaw nie jest gotowy."}, status=404)
    wybrane = random.sample(pytania, min(len(pytania), settings.LICZBA_PYTAN_W_GRZE))
    return JsonResponse(
        {
            "zestaw": zestaw.nazwa,
            "pytania": [{"id": p.pk, "etykieta": p.etykieta, "tresc": p.tresc} for p in wybrane],
        }
    )


@require_POST
def api_odpowiedz(request):
    """Ocenia odpowiedź gracza i zapisuje ją, żeby moderator mógł uzupełnić bazę."""
    try:
        dane = json.loads(request.body or b"{}")
        pytanie_id = int(dane.get("pytanie"))
        tekst = str(dane.get("tekst", ""))
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({"blad": "Nieprawidłowe dane."}, status=400)

    pytanie = get_object_or_404(Pytanie, pk=pytanie_id, status=Pytanie.Status.GOTOWE)
    wyniki = licz_popularnosc(pytanie)
    dopasowana = dopasuj(tekst, [w.odpowiedz for w in wyniki])
    uslugi.zapisz_zgloszenie(pytanie, tekst, Z.GRA, klucz_sesji(request), odpowiedz=dopasowana)

    if dopasowana:
        # Popularność się zmieniła, więc odświeżamy plik z bazą (nie częściej niż co SNAPSHOT_CO_SEKUND).
        uslugi.zapisz_snapshot()

    # Punkty liczymy według stanu sprzed tej odpowiedzi: gracz nie "psuje" sobie własnej niszy,
    # ale następni gracze, którzy na nią wpadną, dostaną już mniej.
    trafiony = next((w for w in wyniki if w.odpowiedz == dopasowana), None) if dopasowana else None
    rzadkie = [w.odpowiedz.nazwa for w in sorted(wyniki, key=lambda w: (w.udzial, w.odpowiedz.nazwa)) if w is not trafiony]
    return JsonResponse(
        {
            "rozpoznano": trafiony is not None,
            "nazwa": trafiony.odpowiedz.nazwa if trafiony else "",
            "punkty": trafiony.punkty if trafiony else 0,
            "udzial_proc": round(trafiony.udzial * 100, 2) if trafiony else 0,
            "ocena": ocena(trafiony.punkty) if trafiony else "",
            "rzadkie": rzadkie[:3],
            # Jak zmieniała się wartość odpowiedzi: punkty TREND_DNI dni temu i liczba graczy w tym czasie.
            "trend": trafiony.trend if trafiony else 0,
            "trend_dni": settings.TREND_DNI,
            "graczy_ostatnio": trafiony.z_gry_ostatnio if trafiony else 0,
            "pierwszy": bool(trafiony) and trafiony.liczba == 0,
        }
    )


# ---------------------------------------------------------------- ankieta
def ankieta(request):
    """Ankieta: jedno pytanie na raz, odpowiedź wpisywana dowolnym tekstem."""
    klucz = request.session.session_key
    pytania = Pytanie.objects.filter(status=Pytanie.Status.ANKIETA)

    if request.method == "POST":
        pytanie = pytania.filter(pk=request.POST.get("pytanie") or 0).first()
        if pytanie:
            if "pomin" in request.POST:
                pominiete = set(request.session.get("ankieta_pomin", []))
                request.session["ankieta_pomin"] = sorted(pominiete | {pytanie.pk})
            else:
                tekst = request.POST.get("tekst", "")
                if not normalizuj(tekst):
                    messages.error(request, "Wpisz odpowiedź albo wybierz „Pomiń”.")
                else:
                    odpowiedz = dopasuj(tekst, list(pytanie.odpowiedzi.all()))
                    if uslugi.zapisz_zgloszenie(pytanie, tekst, Z.ANKIETA, klucz_sesji(request), odpowiedz=odpowiedz):
                        messages.success(request, "Odpowiedź zapisana. Dziękujemy!")
                        uslugi.zapisz_snapshot()  # ograniczone czasowo, więc tanie
        return redirect("gra:ankieta")

    odpowiedziane = set(
        Zgloszenie.objects.filter(sesja=klucz, zrodlo=Z.ANKIETA).values_list("pytanie_id", flat=True)
    ) if klucz else set()
    zrobione = odpowiedziane | set(request.session.get("ankieta_pomin", []))
    razem = pytania.count()
    nastepne = (
        pytania.exclude(pk__in=zrobione)
        .annotate(n=Count("zgloszenia", filter=Q(zgloszenia__zrodlo=Z.ANKIETA)))
        .order_by("n", "?")  # najpierw pytania z najmniejszą liczbą odpowiedzi
    )
    pytanie = nastepne.first()
    wykonane = len(zrobione & set(pytania.values_list("pk", flat=True)))
    return render(
        request,
        "gra/ankieta.html",
        {
            "pytanie": pytanie,
            "zostalo": razem - wykonane,
            "segmenty": ["on" if k < wykonane else "cur" if k == wykonane else "" for k in range(razem)],
            "odpowiedzianych": len(odpowiedziane & set(pytania.values_list("pk", flat=True))),
        },
    )


# ---------------------------------------------------------------- panel moderatora
@staff_member_required
def panel(request):
    pytania = (
        Pytanie.objects.annotate(
            liczba_odp=Count("odpowiedzi", distinct=True),
            liczba_ankiet=Count("zgloszenia", filter=Q(zgloszenia__zrodlo=Z.ANKIETA), distinct=True),
            liczba_z_gry=Count("zgloszenia", filter=Q(zgloszenia__zrodlo=Z.GRA), distinct=True),
            liczba_nowych=Count("zgloszenia", filter=Q(zgloszenia__odpowiedz__isnull=True), distinct=True),
        )
        .prefetch_related("zestawy")
        .order_by("status", "id")
    )
    return render(request, "gra/panel.html", {"pytania": pytania})


@staff_member_required
def panel_pytanie(request, pk):
    pytanie = get_object_or_404(Pytanie, pk=pk)

    if request.method == "POST":
        akcja = request.POST.get("akcja")
        grupa = request.POST.get("grupa", "")
        przyklad = _przyklady(pytanie, [grupa]).get(grupa, "")
        if akcja == "nowa":
            nazwa = " ".join(request.POST.get("nazwa", "").split()) or przyklad
            istniejaca = dopasuj(nazwa, list(pytanie.odpowiedzi.all()))
            if istniejaca:
                _dodaj_alias(istniejaca, przyklad or nazwa)
                messages.info(request, f"„{nazwa}” pasuje do „{istniejaca.nazwa}”, więc dodano ją jako alias.")
            else:
                Odpowiedz.objects.create(pytanie=pytanie, nazwa=nazwa)
                messages.success(request, f"Dodano odpowiedź „{nazwa}”.")
        elif akcja == "alias":
            odpowiedz = get_object_or_404(Odpowiedz, pk=request.POST.get("odpowiedz") or 0, pytanie=pytanie)
            _dodaj_alias(odpowiedz, przyklad)
            messages.success(request, f"„{przyklad}” to teraz alias odpowiedzi „{odpowiedz.nazwa}”.")
        elif akcja == "ustawienia":
            status = request.POST.get("status")
            if status in Pytanie.Status.values:
                pytanie.status = status
                pytanie.save(update_fields=["status"])
            pytanie.zestawy.set(Zestaw.objects.filter(pk__in=request.POST.getlist("zestawy")))
            messages.success(request, "Zapisano status i zestawy.")
        uslugi.przelicz_pytanie(pytanie)
        return redirect("gra:panel_pytanie", pk=pytanie.pk)

    wyniki = licz_popularnosc(pytanie)
    grupy = list(
        pytanie.zgloszenia.values("tekst_norm")
        .annotate(
            ile=Count("id"),
            z_ankiety=Count("id", filter=Q(zrodlo=Z.ANKIETA)),
            z_gry=Count("id", filter=Q(zrodlo=Z.GRA)),
            odpowiedz_id=Max("odpowiedz_id"),
        )
        .order_by("-ile", "tekst_norm")
    )
    nowe = [g for g in grupy if g["odpowiedz_id"] is None][:60]
    przyklady = _przyklady(pytanie, [g["tekst_norm"] for g in nowe])
    for g in nowe:
        g["przyklad"] = przyklady.get(g["tekst_norm"], g["tekst_norm"])
    nowych_razem = sum(1 for g in grupy if g["odpowiedz_id"] is None)
    return render(
        request,
        "gra/panel_pytanie.html",
        {
            "pytanie": pytanie,
            "wyniki": wyniki,
            "nowe": nowe,
            "nowych_razem": nowych_razem,
            "zestawy": Zestaw.objects.all(),
            "wybrane_zestawy": set(pytanie.zestawy.values_list("pk", flat=True)),
            "statusy": Pytanie.Status.choices,
            "liczba_ankiet": pytanie.zgloszenia.filter(zrodlo=Z.ANKIETA).count(),
            "liczba_z_gry": pytanie.zgloszenia.filter(zrodlo=Z.GRA).count(),
            "trend_dni": settings.TREND_DNI,
            "waga_gry": settings.WAGA_GRY,
            "poltrwanie": settings.POLTRWANIE_GRY_DNI,
        },
    )


def _przyklady(pytanie, normy):
    """Dla każdej znormalizowanej grupy wybiera zapis do pokazania moderatorowi:
    najczęstszy, a przy remisie ten z polskimi znakami i wielką literą ("Kurów", nie "kurow")."""
    zapisy = defaultdict(dict)
    for w in (
        pytanie.zgloszenia.filter(tekst_norm__in=normy).values("tekst_norm", "tekst").annotate(ile=Count("id"))
    ):
        zapisy[w["tekst_norm"]][w["tekst"]] = w["ile"]
    return {
        norm: max(
            warianty.items(),
            key=lambda kv: (kv[1], sum(ord(c) > 127 for c in kv[0]), kv[0][:1].isupper(), kv[0]),
        )[0]
        for norm, warianty in zapisy.items()
    }


def _dodaj_alias(odpowiedz, alias):
    alias = " ".join(alias.split())
    if alias and alias not in odpowiedz.nazwy():
        odpowiedz.aliasy = (odpowiedz.aliasy.rstrip("\n") + "\n" + alias).strip("\n")
        odpowiedz.save(update_fields=["aliasy"])


@staff_member_required
def eksport_baza(request):
    odp = HttpResponse(uslugi.snapshot_json(), content_type="application/json; charset=utf-8")
    odp["Content-Disposition"] = 'attachment; filename="baza.json"'
    return odp


@staff_member_required
def eksport_zgloszenia(request):
    odp = HttpResponse(uslugi.zgloszenia_csv(), content_type="text/csv; charset=utf-8")
    odp["Content-Disposition"] = 'attachment; filename="zgloszenia.csv"'
    return odp
