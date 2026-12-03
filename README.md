# Lubelska Nisza

Gra edukacyjna o województwie lubelskim: im rzadsza odpowiedź, tym więcej punktów.
Django + SQLite, bez dodatkowych zależności. Zawiera grę, ankietę do zbierania odpowiedzi
i panel moderatora, w którym z zebranych odpowiedzi powstają pytania do gry.

## Uruchomienie

Wymagany Python 3.12 lub nowszy.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py import_baza       # dane startowe: 3 zestawy, 22 pytania do gry, 9 do ankiety
python manage.py createsuperuser   # konto moderatora
python manage.py runserver
```

| Adres | Do czego służy |
|---|---|
| `/` | gra |
| `/ankieta/` | ankieta (anonimowa, jedna odpowiedź na pytanie na sesję) |
| `/panel/` | panel moderatora (logowanie przez `/admin/login/`) |
| `/admin/` | administracja: pytania, zestawy, odpowiedzi, zgłoszenia |

## Jak z pytania powstaje pytanie do gry

1. **Dodajesz pytanie** w administracji (`/admin/gra/pytanie/add/`) ze statusem *W ankiecie*. Odpowiedzi nie są potrzebne.
2. **Uczestnicy odpowiadają** w `/ankieta/`. Każda odpowiedź to wolny tekst.
3. **Moderujesz** w `/panel/`. Zgłoszenia są pogrupowane (np. „Kurów”, „kurow” i „KURÓW” to jedna pozycja). Przy każdej wybierasz *Dodaj* (nowa odpowiedź) albo *Dołącz* (alias istniejącej). Panel od razu przelicza popularność.
4. **Uruchamiasz pytanie w grze**: gdy ma co najmniej 3 odpowiedzi, zmieniasz status na *Gotowe do gry* i zaznaczasz zestawy. Pytanie może należeć do kilku zestawów.

Odpowiedzi graczy z gry też trafiają do panelu (z oznaczeniem „gra”), więc luki w bazie (np. brakująca marka) uzupełnisz tą samą ścieżką. Domyślnie do popularności liczą się tylko odpowiedzi z ankiety.

## Punktacja

Popularność odpowiedzi to połączenie danych startowych (`waga startowa`, wpisana ręcznie) z prawdziwymi zgłoszeniami z ankiety. Dane startowe działają jak 50 „wirtualnych ankietowanych” rozdzielonych proporcjonalnie do wag, więc nowe pytania działają od razu, a przy kilkuset prawdziwych odpowiedziach dane startowe przestają mieć znaczenie.

Punkty zależą od tego, ile razy odpowiedź jest rzadsza od najpopularniejszej: skala logarytmiczna, od 5 pkt (najpopularniejsza) do 100 pkt (co najmniej 300 razy rzadsza lub nikt jej jeszcze nie podał). Odpowiedź spoza bazy daje 0 pkt. Wszystkie progi są w `config/settings.py`, w sekcji *Ustawienia gry*.

## Gdzie zapisują się dane

* `data/db.sqlite3`: cała baza (to wystarczy do kopii zapasowej, najlepiej gdy serwer nie działa).
* `data/eksport/baza.json`: czytelny zapis całej bazy z popularnością i punktami. Odświeża się po każdej decyzji moderatora, po imporcie i po zgłoszeniu z ankiety (nie częściej niż co 30 s).
* Panel: *Pobierz całą bazę (JSON)* i *Pobierz zgłoszenia (CSV)*. CSV używa średnika i otwiera się w polskim Excelu.
* `python manage.py export_baza` zapisuje JSON i CSV do `data/eksport/` (albo wskazanego `--katalog`).
* `python manage.py import_baza plik.json` wczytuje taki plik z powrotem. Rekordy są aktualizowane, niczego nie usuwamy, więc można go uruchamiać wielokrotnie.
* `python manage.py przelicz` dopasowuje wszystkie zgłoszenia od nowa (po ręcznych zmianach w bazie).

Format odpowiedzi w JSON: `{"nazwa": "Kurów", "aliasy": ["Kurow"], "waga_startowa": 2}`. Pola `zgloszenia`, `udzial` i `punkty` w eksporcie są informacyjne i przy imporcie pomijane.

## Testy

```bash
python manage.py test
```

Testy obejmują dopasowanie odpowiedzi, punktację, API gry, ankietę, panel, eksport i import.

## Przed wdrożeniem na serwer

* Zmienne środowiskowe: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` (po przecinku), `DJANGO_CSRF_TRUSTED_ORIGINS` (np. `https://twoja-domena.pl`), `NISZA_DATA_DIR` (gdzie trzymać dane). Bez klucza aplikacja w trybie produkcyjnym się nie uruchomi.
* Za HTTPS ustaw `DJANGO_HTTPS=1` (bezpieczne ciasteczka, przekierowanie, HSTS). Serwer WWW musi przekazywać nagłówek `X-Forwarded-Proto`.
* Uruchamiaj przez serwer aplikacji, np. `gunicorn config.wsgi`, a pliki statyczne przygotuj poleceniem `collectstatic` i serwuj z serwera WWW (albo dodaj WhiteNoise).
* **Ankieta nie jest zabezpieczona przed nadużyciami.** Jedną odpowiedź na pytanie pilnuje sesja (ciasteczko), więc ktoś, kto czyści ciasteczka, może głosować wielokrotnie. Przy konkursie z nagrodami dodaj ograniczanie liczby zgłoszeń z jednego adresu i CAPTCHA.
* SQLite z trybem WAL wytrzymuje ruch konkursowy (testowane: 60 równoległych uczestników). Gdyby ruch urósł, zmiana na PostgreSQL to zmiana ustawienia `DATABASES`, bez zmian w kodzie.
