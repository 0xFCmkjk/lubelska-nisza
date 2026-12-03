import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from gra import uslugi

DOMYSLNY_PLIK = Path(__file__).resolve().parents[2] / "dane" / "baza_startowa.json"


class Command(BaseCommand):
    help = (
        "Wczytuje zestawy, pytania i odpowiedzi z pliku JSON (ten sam format zapisuje export_baza). "
        "Bez argumentu wczytuje dane startowe dołączone do projektu. Istniejące rekordy są aktualizowane, "
        "zgłoszenia graczy zostają; usuwane są tylko odpowiedzi jawnie wskazane w pliku (pole usun)."
    )

    def add_arguments(self, parser):
        parser.add_argument("plik", nargs="?", default=str(DOMYSLNY_PLIK), help="ścieżka do pliku JSON")

    def handle(self, *args, **opts):
        sciezka = Path(opts["plik"])
        try:
            dane = json.loads(sciezka.read_text(encoding="utf-8"))
            licznik = uslugi.importuj(dane)
        except (OSError, ValueError, KeyError) as exc:
            raise CommandError(f"Nie udało się wczytać {sciezka}: {exc}") from exc
        uslugi.zapisz_snapshot(force=True)
        self.stdout.write(
            self.style.SUCCESS(
                f"Wczytano: zestawy {licznik['zestawy']}, pytania {licznik['pytania']}, odpowiedzi {licznik['odpowiedzi']}."
            )
        )
