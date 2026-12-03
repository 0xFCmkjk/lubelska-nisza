from django.core.management.base import BaseCommand

from gra import uslugi
from gra.models import Pytanie


class Command(BaseCommand):
    help = "Dopasowuje wszystkie zgłoszenia do aktualnych odpowiedzi i odświeża plik data/eksport/baza.json."

    def handle(self, *args, **opts):
        n = 0
        for pytanie in Pytanie.objects.all():
            uslugi.przelicz_pytanie(pytanie, snapshot=False)
            n += 1
        sciezka = uslugi.zapisz_snapshot(force=True)
        self.stdout.write(self.style.SUCCESS(f"Przeliczono pytań: {n}. Baza zapisana w {sciezka}."))
