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
python manage.py import_baza       # dane startowe: 3 zestawy, 21 pytań do gry, 8 do ankiety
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

Odpowiedzi graczy z gry też trafiają do panelu (z oznaczeniem „gra”), więc luki w bazie (np. brakująca marka) uzupełnisz tą samą ścieżką. Gdy dodasz taką odpowiedź, zgłoszenia graczy od razu zaczynają się liczyć do jej popularności.

## Punktacja

Popularność odpowiedzi łączy trzy źródła:

* **dane startowe** (`waga startowa`, policzona z danych GUS i Wikipedii, zob. niżej): działają jak 50 „wirtualnych ankietowanych” rozdzielonych proporcjonalnie do wag, więc nowe pytania działają od razu,
* **ankietę**: każdy ankietowany liczy się raz,
* **grę**: każda rozpoznana odpowiedź gracza zmienia popularność, więc punktacja żyje razem z grą.

Zasady dla odpowiedzi z gry (ustawienia w `config/settings.py`):

* Gracz liczy się **raz dziennie** na daną odpowiedź (po sesji), więc granie w kółko tego samego zestawu nie podbija popularności.
* Gracz jest wart `WAGA_GRY` = 0,5 ankietowanego, bo gracze celowo szukają rzadkich odpowiedzi.
* Głos gracza **słabnie z czasem**: po `POLTRWANIE_GRY_DNI` = 30 dniach waży o połowę mniej. Nisza, na którą zaczyna wpadać wielu graczy, traci punkty, a gdy gracze o niej zapomną, znów zyskuje.
* Gracz dostaje punkty według stanu sprzed swojej odpowiedzi. Kolejni gracze, którzy podadzą to samo, dostaną już mniej.
* Po każdej odpowiedzi gracz widzi, jak zmieniła się jej wartość w ostatnich `TREND_DNI` = 7 dniach (np. „straciła 12 pkt: coraz więcej graczy na nią wpada”) albo komunikat „Odkrywasz niszę!”, gdy podał ją jako pierwszy. Moderator widzi ten sam trend w kolumnie *Trend* w panelu.

`WAGA_GRY = 0` wyłącza wpływ gry (popularność liczy się wtedy jak dawniej, tylko z ankiety), a `POLTRWANIE_GRY_DNI = 0` wyłącza słabnięcie głosów.

Punkty zależą od tego, ile razy odpowiedź jest rzadsza od najpopularniejszej: skala logarytmiczna, od 5 pkt (najpopularniejsza) do 100 pkt (co najmniej 300 razy rzadsza lub nikt jej jeszcze nie podał). Odpowiedź spoza bazy daje 0 pkt. Wszystkie progi są w `config/settings.py`, w sekcji *Ustawienia gry*.

## Baza odpowiedzi

Pytania do gry mają **zamknięte, sprawdzalne listy odpowiedzi**: miasta, powiaty i dzielnice Lublina, a nie dowolne miejscowości, zabytki czy osoby. Takich list nie da się wyczerpać jednym ruchem, a każda poprawna odpowiedź jest w bazie, więc gracz szukający niszy nie trafia na „0 pkt” za coś, czego po prostu nikt nie dopisał. Pytania z niemal nieskończoną liczbą poprawnych odpowiedzi (miejscowość, osoba, wydarzenie, atrakcja Lublina, kościół) zostały wycofane do archiwum. Ich zgłoszenia zostają w bazie i w eksporcie.

| Pytanie | Lista odpowiedzi | Waga startowa |
|---|---|---|
| Miasto, Małe miasto (< 10 000 mieszkańców) | 58 miast z GUS (Bank Danych Lokalnych) | mieszkańcy i wyświetlenia artykułu |
| Powiat | 20 powiatów i 4 miasta na prawach powiatu (GUS) | wyświetlenia |
| Rzeka, Jezioro, Park, Rezerwat | kategorie i listy Wikipedii (rzeki sprawdzone po tekście artykułu) | wyświetlenia |
| Dzielnica | 27 dzielnic Lublina (Czechów, Czuby i Węglin, północny i południowy, jako jedna odpowiedź) | mieszkańcy i wyświetlenia |
| Uczelnia | kategorie Wikipedii | liczba studentów (GUS) i wyświetlenia |
| Zamek lub pałac, Muzeum, Scena, Festiwal, Pomnik historii, Firma, Smak, Klub sportowy, Dziki ssak, Przejście graniczne | kategorie i listy Wikipedii | wyświetlenia |
| Uprawa (≥ 10% krajowych zbiorów) | GUS: udział województwa w zbiorach | udział i wyświetlenia |
| Drzewo | GUS: skład gatunkowy lasów | udział w lasach i wyświetlenia |

Źródło każdego pytania jest zapisane w polu `zrodlo` w `gra/dane/baza_startowa.json`.

**Skąd wagi startowe.** Miarą tego, jak znana jest odpowiedź, jest liczba wyświetleń jej artykułu w polskiej Wikipedii w ostatnich 60 dniach przed budową (bez botów, po przekierowaniach; okres jest zapisany w pliku w polu `zrodla`). Jednodniowe skoki, np. gdy artykuł trafi na stronę główną, są przycięte: żaden dzień nie liczy się więcej niż trzykrotność mediany dziennych wyświetleń. Tam, gdzie jest sensowna liczba z GUS (mieszkańcy, udział w zbiorach, liczba studentów), wskaźnik to średnia geometryczna obu. Najbardziej znana odpowiedź dostaje wagę 500, a pozostałe proporcjonalnie do wskaźnika podniesionego do potęgi dobranej tak, żeby najmniej znana jedna czwarta odpowiedzi była warta pełne 100 pkt (w krótkich listach znanych podobnie, jak powiaty czy Pomniki Historii, najrzadsze odpowiedzi startują od 60–70 pkt). Kilka odpowiedzi ma ręczną poprawkę (np. artykuł o mieście dla miasta na prawach powiatu w pytaniu o powiat), opisaną w komentarzu przy definicji.

**Jak przebudować bazę.** Definicje pytań są w `narzedzia/pytania.py`, a plik buduje:

```bash
python narzedzia/buduj_baze.py            # zapisuje gra/dane/baza_startowa.json i wypisuje raport
python narzedzia/buduj_baze.py --raport   # dodatkowo wszystkie odpowiedzi z wagą i punktami
python manage.py import_baza              # wczytuje nową wersję do bazy
```

Skrypt potrzebuje dostępu do `bdl.stat.gov.pl` i `pl.wikipedia.org`. Wyświetlenia pobiera hurtem (50 artykułów w zapytaniu), a gdy Wikipedia prosi o przerwę, czeka tyle, ile każe, i wypisuje to na bieżąco. Odpowiedzi serwerów zapisuje w `narzedzia/.cache`, więc kolejne uruchomienia są szybkie i dają ten sam wynik. Świeże dane: usuń ten katalog. Skrypt przerywa pracę, gdy jeden zapis (np. alias) pasowałby do dwóch różnych odpowiedzi.

## Wygląd i pikselowe ilustracje

Strona jest minimalistyczna: biała plansza z kafelkami (jeden kafelek na pytanie, w kolorze rzadkości odpowiedzi), przyciski w stylu klawiszy i pikselowy krój Jersey 10 do liczb i etykiet. Kolory rzadkości są jak rzadkość przedmiotów w grach: szary (oczywista), zielony, niebieski, fioletowy i złoty (perełka). Strona ma tryb ciemny (nocą słońce w panoramie zmienia się w księżyc).

Pikselowe ilustracje (Brama Krakowska, Zamek Lubelski, ratusz w Zamościu, Kozłówka, Kazimierz Dolny, kościół na wodzie w Zwierzyńcu) są w `gra/piksele.py` jako siatki znaków: jeden znak to jeden piksel w kolorze z `PALETA`, a `.` to piksel przezroczysty. Szablony wstawiają je jako SVG tagami `{% piksel "brama" %}` i `{% panorama %}`. Nowy obrazek to nowa lista w `OBRAZKI` (wszystkie wiersze tej samej długości, test to sprawdza).

## Gdzie zapisują się dane

* `data/db.sqlite3`: cała baza (to wystarczy do kopii zapasowej, najlepiej gdy serwer nie działa).
* `data/eksport/baza.json`: czytelny zapis całej bazy z popularnością, punktami i trendem. Odświeża się po każdej decyzji moderatora, po imporcie oraz po zgłoszeniu z ankiety lub rozpoznanej odpowiedzi z gry (nie częściej niż co 30 s).
* Panel: *Pobierz całą bazę (JSON)* i *Pobierz zgłoszenia (CSV)*. CSV używa średnika i otwiera się w polskim Excelu.
* `python manage.py export_baza` zapisuje JSON i CSV do `data/eksport/` (albo wskazanego `--katalog`).
* `python manage.py import_baza plik.json` wczytuje taki plik z powrotem (bez argumentu: dane startowe). Rekordy są aktualizowane, a zgłoszenia uczestników zostają, więc można go uruchamiać wielokrotnie. Po imporcie wszystkie zgłoszenia są dopasowywane od nowa.
* `python manage.py przelicz` dopasowuje wszystkie zgłoszenia od nowa (po ręcznych zmianach w bazie).

Format odpowiedzi w JSON: `{"nazwa": "Kurów", "aliasy": ["Kurow"], "waga_startowa": 2}`. Pola `zgloszenia`, `z_ankiety`, `z_gry`, `udzial`, `punkty` i `trend` w eksporcie są informacyjne i przy imporcie pomijane.

Pola, dzięki którym nowa wersja danych aktualizuje działającą bazę zamiast tworzyć kopie:

* `dawniej` (przy zestawie, pytaniu lub odpowiedzi): poprzednia nazwa albo treść. Rekord zmienia nazwę i zachowuje zgłoszenia.
* `usun` (przy pytaniu): nazwy odpowiedzi do usunięcia (duplikaty z poprzednich wersji). Ich zgłoszenia są dopasowywane od nowa, zwykle do odpowiedzi, która przejęła ich alias.
* `tylko_istniejace` (przy pytaniu): pytanie jest aktualizowane (np. przeniesione do archiwum), ale do nowej bazy nie jest dodawane.

## Testy

```bash
python manage.py test
```

Testy obejmują dopasowanie odpowiedzi, punktację (także wpływ gry, słabnięcie głosów i trend), API gry, ankietę, panel, eksport i import.

## Przed wdrożeniem na serwer

* Zmienne środowiskowe: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` (po przecinku), `DJANGO_CSRF_TRUSTED_ORIGINS` (np. `https://twoja-domena.pl`), `NISZA_DATA_DIR` (gdzie trzymać dane). Bez klucza aplikacja w trybie produkcyjnym się nie uruchomi.
* Za HTTPS ustaw `DJANGO_HTTPS=1` (bezpieczne ciasteczka, przekierowanie, HSTS). Serwer WWW musi przekazywać nagłówek `X-Forwarded-Proto`.
* Uruchamiaj przez serwer aplikacji, np. `gunicorn config.wsgi`, a pliki statyczne przygotuj poleceniem `collectstatic` i serwuj z serwera WWW (albo dodaj WhiteNoise).
* **Ankieta i gra nie są zabezpieczone przed nadużyciami.** Jedną odpowiedź na pytanie (w grze: jedną dziennie) pilnuje sesja (ciasteczko), więc ktoś, kto czyści ciasteczka, może głosować wielokrotnie i przesuwać popularność. Przy konkursie z nagrodami dodaj ograniczanie liczby zgłoszeń z jednego adresu i CAPTCHA albo ustaw `WAGA_GRY = 0`.
* SQLite z trybem WAL wytrzymuje ruch konkursowy (testowane: 60 równoległych uczestników). Gdyby ruch urósł, zmiana na PostgreSQL to zmiana ustawienia `DATABASES`, bez zmian w kodzie.
