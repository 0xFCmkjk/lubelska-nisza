from django.urls import path

from . import views

app_name = "gra"

urlpatterns = [
    path("", views.start, name="start"),
    path("api/zestaw/<int:pk>/", views.api_zestaw, name="api_zestaw"),
    path("api/odpowiedz/", views.api_odpowiedz, name="api_odpowiedz"),
    path("ankieta/", views.ankieta, name="ankieta"),
    path("panel/", views.panel, name="panel"),
    path("panel/pytanie/<int:pk>/", views.panel_pytanie, name="panel_pytanie"),
    path("panel/eksport/baza.json", views.eksport_baza, name="eksport_baza"),
    path("panel/eksport/zgloszenia.csv", views.eksport_zgloszenia, name="eksport_zgloszenia"),
]
