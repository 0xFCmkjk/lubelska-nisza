# Wdrożenie na PythonAnywhere

Poniżej `TWOJ_LOGIN` to login z PythonAnywhere (adres strony: `TWOJ_LOGIN.pythonanywhere.com`).
Nazwy przycisków w panelu PythonAnywhere mogą się nieznacznie różnić od tych tutaj.

## 1. Kod na GitHubie

Na swoim komputerze, w folderze projektu:

```bash
git init
git add .
git commit -m "Lubelska Nisza"
git branch -M main
git remote add origin https://github.com/TWOJ_GITHUB/lubelska-nisza.git
git push -u origin main
```

Folder `data/` jest w `.gitignore`, więc baza nie trafi do repozytorium. Jeśli repozytorium jest prywatne, na PythonAnywhere
potrzebujesz tokenu dostępu do klonowania (albo ustaw repozytorium jako publiczne).

## 2. Kod i środowisko na PythonAnywhere

Zakładka **Consoles**, nowa konsola **Bash**:

```bash
git clone https://github.com/TWOJ_GITHUB/lubelska-nisza.git nisza
mkvirtualenv --python=python3.12 nisza
pip install -r nisza/requirements.txt
```

Projekt wymaga Pythona 3.12 lub nowszego. Jeśli `python3.12` nie istnieje, użyj nowszej wersji, którą oferuje PythonAnywhere
(`ls /usr/bin/python3*`).

## 3. Zmienne środowiskowe

Wygeneruj klucz:

```bash
python -c "import secrets; print(secrets.token_urlsafe(60))"
```

Dopisz do `~/.bashrc` (żeby komendy `manage.py` w konsoli widziały te same ustawienia co strona):

```bash
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY='WKLEJ_WYGENEROWANY_KLUCZ'
export DJANGO_ALLOWED_HOSTS='TWOJ_LOGIN.pythonanywhere.com'
export DJANGO_CSRF_TRUSTED_ORIGINS='https://TWOJ_LOGIN.pythonanywhere.com'
export DJANGO_HTTPS=1
export NISZA_DATA_DIR=/home/TWOJ_LOGIN/nisza-data
```

Potem `source ~/.bashrc`. Dane (baza i eksporty) trafią do `nisza-data`, poza repozytorium, więc `git pull` ich nie ruszy.

## 4. Baza, konto moderatora, pliki statyczne

```bash
cd ~/nisza
python manage.py migrate
python manage.py import_baza
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

## 5. Aplikacja webowa

Zakładka **Web**, **Add a new web app**, wybierz **Manual configuration** (nie „Django”) i wersję Pythona z kroku 2.

Na stronie aplikacji ustaw:

* **Source code**: `/home/TWOJ_LOGIN/nisza`
* **Working directory**: `/home/TWOJ_LOGIN/nisza`
* **Virtualenv**: `/home/TWOJ_LOGIN/.virtualenvs/nisza`
* **Static files**: URL `/static/`, katalog `/home/TWOJ_LOGIN/nisza/staticfiles`

Kliknij link do **WSGI configuration file** i zastąp całą zawartość tym (zmień `TWOJ_LOGIN` i klucz):

```python
import os
import sys

sciezka = "/home/TWOJ_LOGIN/nisza"
if sciezka not in sys.path:
    sys.path.insert(0, sciezka)

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "0"
os.environ["DJANGO_SECRET_KEY"] = "WKLEJ_TEN_SAM_KLUCZ"
os.environ["DJANGO_ALLOWED_HOSTS"] = "TWOJ_LOGIN.pythonanywhere.com"
os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://TWOJ_LOGIN.pythonanywhere.com"
os.environ["DJANGO_HTTPS"] = "1"
os.environ["NISZA_DATA_DIR"] = "/home/TWOJ_LOGIN/nisza-data"

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
```

Zapisz plik i kliknij zielony przycisk **Reload**.

## 6. Sprawdzenie

* `https://TWOJ_LOGIN.pythonanywhere.com/` powinna pokazać grę z trzema zestawami.
* `/ankieta/` pokazuje ankietę, a `/panel/` przekierowuje do logowania. Zaloguj się kontem z `createsuperuser`.

## 7. Aktualizacja po zmianach w kodzie

W konsoli Bash:

```bash
cd ~/nisza
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py import_baza          # nowa wersja bazy odpowiedzi; zgłoszenia zostają
python manage.py collectstatic --noinput
```

Potem **Reload** w zakładce Web.

## 8. Kopie zapasowe

Cała baza to jeden plik: `/home/TWOJ_LOGIN/nisza-data/db.sqlite3`. Regularnie pobieraj go z zakładki **Files** albo wykonaj
`python manage.py export_baza` i pobierz `nisza-data/eksport/baza.json` oraz `zgloszenia.csv`.

## Gdy coś nie działa

Pierwsze miejsce do sprawdzenia to **Error log** w zakładce Web.

| Objaw | Przyczyna i rozwiązanie |
|---|---|
| `DisallowedHost` | `DJANGO_ALLOWED_HOSTS` nie zawiera adresu strony. |
| Błąd 403 (CSRF) przy wysyłaniu ankiety lub logowaniu | Sprawdź `DJANGO_CSRF_TRUSTED_ORIGINS`, musi zawierać `https://` i dokładny adres. |
| Pętla przekierowań | Usuń `DJANGO_HTTPS` z pliku WSGI i z `.bashrc`, potem Reload. |
| Strona bez stylów | Brak mapowania `/static/` albo nie wykonano `collectstatic`. |
| `ImproperlyConfigured: Ustaw DJANGO_SECRET_KEY` | Brak klucza w pliku WSGI. |
| Błąd importu Django lub składni | Wirtualne środowisko ma za starego Pythona (potrzebny 3.12+) albo w zakładce Web wskazano złą ścieżkę virtualenv. |
| Konto przestało działać po czasie | Darmowe konta wymagają okresowego przedłużenia, sprawdź w zakładce Web. |
