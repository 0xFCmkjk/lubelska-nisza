from django.contrib import admin, messages

from . import uslugi
from .models import Odpowiedz, Pytanie, Zestaw, Zgloszenie


class OdpowiedzInline(admin.TabularInline):
    model = Odpowiedz
    extra = 0
    fields = ("nazwa", "aliasy", "waga_startowa")


@admin.register(Zestaw)
class ZestawAdmin(admin.ModelAdmin):
    list_display = ("nazwa", "opis", "kolejnosc", "aktywny", "liczba_pytan")
    list_editable = ("kolejnosc", "aktywny")

    @admin.display(description="pytań")
    def liczba_pytan(self, obj):
        return obj.pytania.count()


@admin.register(Pytanie)
class PytanieAdmin(admin.ModelAdmin):
    list_display = ("etykieta", "tresc", "status", "liczba_odpowiedzi", "liczba_zgloszen")
    list_filter = ("status", "zestawy")
    search_fields = ("tresc", "etykieta")
    filter_horizontal = ("zestawy",)
    inlines = [OdpowiedzInline]
    actions = ["przelicz"]

    @admin.display(description="odpowiedzi")
    def liczba_odpowiedzi(self, obj):
        return obj.odpowiedzi.count()

    @admin.display(description="zgłoszeń")
    def liczba_zgloszen(self, obj):
        return obj.zgloszenia.count()

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Po zmianie odpowiedzi lub aliasów dopasowujemy zgłoszenia na nowo.
        uslugi.przelicz_pytanie(form.instance)

    @admin.action(description="Dopasuj zgłoszenia na nowo i zapisz bazę do pliku")
    def przelicz(self, request, queryset):
        for p in queryset:
            uslugi.przelicz_pytanie(p, snapshot=False)
        uslugi.zapisz_snapshot(force=True)
        self.message_user(request, f"Przeliczono pytań: {queryset.count()}.", messages.SUCCESS)


@admin.register(Zgloszenie)
class ZgloszenieAdmin(admin.ModelAdmin):
    list_display = ("utworzono", "zrodlo", "pytanie", "tekst", "odpowiedz")
    list_filter = ("zrodlo", "pytanie")
    search_fields = ("tekst", "tekst_norm")
    readonly_fields = ("tekst_norm", "sesja", "utworzono")
    list_select_related = ("pytanie", "odpowiedz")
