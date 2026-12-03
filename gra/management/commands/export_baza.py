from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from gra import uslugi


class Command(BaseCommand):
    help = "Zapisuje całą bazę (JSON z popularnością odpowiedzi) oraz wszystkie zgłoszenia (CSV) do plików."

    def add_arguments(self, parser):
        parser.add_argument(
            "--katalog", default=str(settings.EKSPORT_DIR), help="katalog docelowy (domyślnie data/eksport)"
        )

    def handle(self, *args, **opts):
        katalog = Path(opts["katalog"])
        katalog.mkdir(parents=True, exist_ok=True)
        baza = uslugi.zapisz_snapshot(force=True, sciezka=katalog / "baza.json")
        csv_plik = katalog / "zgloszenia.csv"
        csv_plik.write_text(uslugi.zgloszenia_csv(), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Zapisano:\n  {baza}\n  {csv_plik}"))
