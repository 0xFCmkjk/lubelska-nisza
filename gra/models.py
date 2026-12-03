from django.db import models
from django.db.models import Q


class Zestaw(models.Model):
    """Zestaw pytań, który gracz wybiera na ekranie startowym."""

    nazwa = models.CharField("nazwa", max_length=120, unique=True)
    opis = models.CharField("opis", max_length=255, blank=True)
    kolejnosc = models.PositiveSmallIntegerField("kolejność", default=0)
    aktywny = models.BooleanField("widoczny w grze", default=True)

    class Meta:
        ordering = ["kolejnosc", "nazwa"]
        verbose_name = "zestaw"
        verbose_name_plural = "zestawy"

    def __str__(self):
        return self.nazwa


class Pytanie(models.Model):
    """Pytanie istnieje niezależnie od zestawów: najpierw trafia do ankiety (prototyp),
    a po zebraniu odpowiedzi można je przypisać do zestawów i udostępnić w grze."""

    class Status(models.TextChoices):
        ANKIETA = "ankieta", "W ankiecie (prototyp)"
        GOTOWE = "gotowe", "Gotowe do gry"
        ARCHIWUM = "archiwum", "Archiwum"

    etykieta = models.CharField(
        "krótka nazwa", max_length=40, help_text="Na przykład: Miasto, Rzeka. Widoczna w podsumowaniu gry."
    )
    tresc = models.CharField("treść pytania", max_length=255, unique=True)
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.ANKIETA)
    zestawy = models.ManyToManyField(Zestaw, verbose_name="zestawy", blank=True, related_name="pytania")
    utworzono = models.DateTimeField("utworzono", auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "pytanie"
        verbose_name_plural = "pytania"

    def __str__(self):
        return f"{self.etykieta}: {self.tresc}"


class Odpowiedz(models.Model):
    """Zatwierdzona odpowiedź na pytanie. Zgłoszenia graczy są do niej dopasowywane."""

    pytanie = models.ForeignKey(Pytanie, on_delete=models.CASCADE, related_name="odpowiedzi")
    nazwa = models.CharField("nazwa", max_length=200)
    aliasy = models.TextField("aliasy", blank=True, help_text="Inne poprawne zapisy, po jednym w linii.")
    waga_startowa = models.PositiveIntegerField(
        "waga startowa",
        default=0,
        help_text="Szacunkowa popularność na start (im większa, tym mniej punktów). "
        "Z czasem zastępują ją zgłoszenia z ankiety. 0 oznacza brak danych startowych.",
    )

    class Meta:
        ordering = ["pytanie_id", "nazwa"]
        verbose_name = "odpowiedź"
        verbose_name_plural = "odpowiedzi"
        constraints = [models.UniqueConstraint(fields=["pytanie", "nazwa"], name="unikalna_odpowiedz_w_pytaniu")]

    def __str__(self):
        return self.nazwa

    def aliasy_lista(self):
        return [a.strip() for a in self.aliasy.splitlines() if a.strip()]

    def nazwy(self):
        return [self.nazwa, *self.aliasy_lista()]


class Zgloszenie(models.Model):
    """Pojedyncza odpowiedź wpisana przez uczestnika ankiety albo gracza."""

    class Zrodlo(models.TextChoices):
        ANKIETA = "ankieta", "Ankieta"
        GRA = "gra", "Gra"

    pytanie = models.ForeignKey(Pytanie, on_delete=models.CASCADE, related_name="zgloszenia")
    tekst = models.CharField("wpisany tekst", max_length=200)
    tekst_norm = models.CharField("tekst znormalizowany", max_length=200, db_index=True)
    odpowiedz = models.ForeignKey(
        Odpowiedz, on_delete=models.SET_NULL, null=True, blank=True, related_name="zgloszenia",
        verbose_name="dopasowana odpowiedź",
    )
    zrodlo = models.CharField("źródło", max_length=10, choices=Zrodlo.choices)
    sesja = models.CharField("sesja", max_length=64, blank=True)
    utworzono = models.DateTimeField("data", auto_now_add=True)

    class Meta:
        ordering = ["-utworzono", "-id"]
        verbose_name = "zgłoszenie"
        verbose_name_plural = "zgłoszenia"
        indexes = [models.Index(fields=["pytanie", "tekst_norm"])]
        constraints = [
            # Jedna osoba (sesja) odpowiada w ankiecie na dane pytanie tylko raz.
            models.UniqueConstraint(
                fields=["pytanie", "sesja"],
                condition=Q(zrodlo="ankieta"),
                name="jedna_odpowiedz_z_ankiety_na_sesje",
            )
        ]

    def __str__(self):
        return f"{self.tekst} ({self.get_zrodlo_display()})"
