"""Ustawienia projektu Lubelska Nisza.

Wartości wrażliwe i zależne od środowiska czytamy ze zmiennych środowiskowych,
a domyślne ustawienia nadają się do pracy lokalnej.
"""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

# Wszystko, co aplikacja zapisuje (baza SQLite, eksporty), trafia do jednego katalogu.
DATA_DIR = Path(os.environ.get("NISZA_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-niebezpieczny-klucz-zmien-w-produkcji")
if not DEBUG and SECRET_KEY.startswith("dev-only"):
    raise ImproperlyConfigured("Ustaw DJANGO_SECRET_KEY, gdy DJANGO_DEBUG=0.")

ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",") if h]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "gra",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        "OPTIONS": {
            # WAL pozwala czytać bazę w trakcie zapisu, IMMEDIATE unika błędów "database is locked"
            # przy równoczesnych zapisach z ankiety.
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL;",
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pl"
TIME_ZONE = "Europe/Warsaw"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "admin:login"

# Anonimowy uczestnik jest rozpoznawany po sesji, więc trzymamy ją pół roku.
SESSION_COOKIE_AGE = 60 * 60 * 24 * 180
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# Na serwerze z HTTPS (zwykle za nginx-em) ustaw DJANGO_HTTPS=1: włącza bezpieczne ciasteczka,
# przekierowanie na HTTPS i HSTS. Nginx musi przekazywać nagłówek X-Forwarded-Proto.
if os.environ.get("DJANGO_HTTPS") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30

# ---------------------------------------------------------------- Ustawienia gry
# Ile pytań losujemy z zestawu.
LICZBA_PYTAN_W_GRZE = 7
# Pytanie trafia do gry dopiero, gdy ma co najmniej tyle zatwierdzonych odpowiedzi.
MIN_ODPOWIEDZI_W_PYTANIU = 3
# Zestaw jest widoczny na liście, gdy ma co najmniej tyle pytań gotowych do gry.
MIN_PYTAN_W_ZESTAWIE = 3

# Punktacja: odpowiedź X razy rzadsza od najpopularniejszej dostaje 100 pkt, gdy X >= SKALA_RZADKOSCI.
SKALA_RZADKOSCI = 300
MIN_PUNKTOW = 5
# Waga danych startowych (wpisanych ręcznie) wyrażona w "wirtualnych ankietowanych".
# Im więcej prawdziwych zgłoszeń, tym mniejszy ich wpływ. Ustaw 0, by liczyć tylko zgłoszenia.
SILA_DANYCH_STARTOWYCH = 50
# Odpowiedzi graczy też zmieniają popularność. Każdy gracz liczy się raz dziennie na daną odpowiedź
# (ponowne granie tego samego dnia jej nie podbija), a jego głos jest wart tyle ankietowanych.
# Gracze celowo szukają rzadkich odpowiedzi, dlatego ich głos waży mniej niż ankieta. 0 wyłącza wpływ gry.
WAGA_GRY = 0.5
# Głos gracza z czasem słabnie: po tylu dniach jest wart o połowę mniej (0 = nie słabnie).
# Odkryta nisza traci więc punkty, gdy wielu graczy na nią wpada, i odzyskuje je, gdy o niej zapomną.
POLTRWANIE_GRY_DNI = 30
# Z jakim okresem porównujemy punktację, pokazując graczowi i moderatorowi trend (np. "-12 pkt w 7 dni").
TREND_DNI = 7
# Maksymalna długość zapisywanej odpowiedzi.
MAX_DLUGOSC_ODPOWIEDZI = 120

# Automatyczny zapis całej bazy do pliku JSON (z ograniczeniem częstotliwości).
EKSPORT_DIR = DATA_DIR / "eksport"
SNAPSHOT_CO_SEKUND = 30
